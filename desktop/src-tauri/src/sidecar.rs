use serde_json::{json, Value};
use std::path::{Path, PathBuf};
use std::process::Stdio;
use std::sync::atomic::{AtomicU64, Ordering};
use tauri::{AppHandle, Manager};
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader, BufWriter};
use tokio::process::{Child, ChildStdin, ChildStdout, Command};
use tokio::sync::Mutex;

struct RpcProcess {
    _child: Child,
    stdin: BufWriter<ChildStdin>,
    stdout: BufReader<ChildStdout>,
}

pub struct PythonSidecar {
    proc: Mutex<Option<RpcProcess>>,
    next_id: AtomicU64,
    pythonpath: String,
}

impl PythonSidecar {
    pub fn new(app: &AppHandle) -> Self {
        let pythonpath = resolve_pythonpath(app);
        Self {
            proc: Mutex::new(None),
            next_id: AtomicU64::new(1),
            pythonpath,
        }
    }

    async fn spawn(&self) -> Result<RpcProcess, String> {
        let mut cmd = Command::new("python3");
        cmd.args(["-u", "-m", "pesforge.rpc"])
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::inherit());

        if !self.pythonpath.is_empty() {
            let merged = match std::env::var("PYTHONPATH") {
                Ok(existing) if !existing.is_empty() => {
                    format!("{}:{}", self.pythonpath, existing)
                }
                _ => self.pythonpath.clone(),
            };
            cmd.env("PYTHONPATH", merged);
        }

        let mut child = cmd
            .spawn()
            .map_err(|e| format!("Failed to start python3 backend: {e}"))?;
        let stdin = child.stdin.take().ok_or("Missing sidecar stdin")?;
        let stdout = child.stdout.take().ok_or("Missing sidecar stdout")?;

        Ok(RpcProcess {
            _child: child,
            stdin: BufWriter::new(stdin),
            stdout: BufReader::new(stdout),
        })
    }

    pub async fn call(&self, method: &str, params: Value) -> Result<Value, String> {
        let id = self.next_id.fetch_add(1, Ordering::Relaxed);
        let req = json!({
            "jsonrpc": "2.0",
            "id": id,
            "method": method,
            "params": params,
        });
        let line = serde_json::to_string(&req).map_err(|e| e.to_string())?;

        let mut guard = self.proc.lock().await;
        if guard.is_none() {
            *guard = Some(self.spawn().await?);
        }

        let proc_ref = guard.as_mut().expect("sidecar spawned");
        if let Err(err) = proc_ref.stdin.write_all(line.as_bytes()).await {
            *guard = None;
            return Err(format!("RPC write error: {err}"));
        }
        if let Err(err) = proc_ref.stdin.write_all(b"\n").await {
            *guard = None;
            return Err(format!("RPC newline error: {err}"));
        }
        if let Err(err) = proc_ref.stdin.flush().await {
            *guard = None;
            return Err(format!("RPC flush error: {err}"));
        }

        let mut resp_line = String::new();
        let read_res = proc_ref.stdout.read_line(&mut resp_line).await;
        match read_res {
            Ok(0) => {
                *guard = None;
                return Err("Python backend closed unexpectedly".into());
            }
            Err(err) => {
                *guard = None;
                return Err(format!("RPC read error: {err}"));
            }
            Ok(_) => {}
        }

        let resp: Value = serde_json::from_str(resp_line.trim())
            .map_err(|e| format!("Invalid RPC JSON response: {e}"))?;
        if let Some(err) = resp.get("error") {
            let msg = err
                .get("message")
                .and_then(|v| v.as_str())
                .unwrap_or("Unknown backend error");
            return Err(msg.to_string());
        }
        Ok(resp.get("result").cloned().unwrap_or(Value::Null))
    }
}

fn has_pesforge_pkg(dir: &Path) -> bool {
    dir.join("pesforge").join("__init__.py").is_file()
}

fn resolve_pythonpath(app: &AppHandle) -> String {
    if let Ok(env_dir) = std::env::var("PESFORGE_HOME") {
        let p = PathBuf::from(env_dir);
        if has_pesforge_pkg(&p) {
            return p.to_string_lossy().to_string();
        }
    }

    if let Ok(res_dir) = app.path().resource_dir() {
        let py_dir = res_dir.join("python");
        if has_pesforge_pkg(&py_dir) {
            return py_dir.to_string_lossy().to_string();
        }
        if has_pesforge_pkg(&res_dir) {
            return res_dir.to_string_lossy().to_string();
        }
    }

    let mut candidates: Vec<PathBuf> = Vec::new();
    if let Ok(cwd) = std::env::current_dir() {
        for anc in cwd.ancestors().take(5) {
            candidates.push(anc.to_path_buf());
        }
    }
    if let Ok(exe) = std::env::current_exe() {
        for anc in exe.ancestors().take(6) {
            candidates.push(anc.to_path_buf());
        }
    }
    for cand in candidates {
        if has_pesforge_pkg(&cand) {
            return cand.to_string_lossy().to_string();
        }
    }
    String::new()
}
