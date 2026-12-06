#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod sidecar;

use serde_json::{json, Value};
use sidecar::PythonSidecar;
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use tauri::{Emitter, Manager, State, WindowEvent};

struct AppState {
    sidecar: PythonSidecar,
    allow_close: AtomicBool,
}

#[tauri::command]
async fn rpc_call(
    state: State<'_, AppState>,
    method: String,
    params: Option<Value>,
) -> Result<Value, String> {
    state
        .sidecar
        .call(&method, params.unwrap_or_else(|| json!({})))
        .await
}

#[tauri::command]
fn startup_db() -> Option<String> {
    let args: Vec<String> = std::env::args().collect();
    if let Some(pos) = args.iter().position(|a| a == "--db") {
        if let Some(path) = args.get(pos + 1) {
            return Some(path.clone());
        }
    }
    std::env::var("PESFORGE_DB").ok().filter(|s| !s.is_empty())
}

#[tauri::command]
fn force_close(app: tauri::AppHandle, state: State<'_, AppState>) {
    state.allow_close.store(true, Ordering::SeqCst);
    if let Some(win) = app.get_webview_window("main") {
        let _ = win.close();
    }
}

#[tauri::command]
fn open_in_file_manager(path: String) -> Result<(), String> {
    let target = std::path::Path::new(&path);
    let dir = if target.is_file() {
        target.parent().unwrap_or(target)
    } else {
        target
    };
    Command::new("xdg-open")
        .arg(dir)
        .spawn()
        .map_err(|e| format!("Failed to open path: {e}"))?;
    Ok(())
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .setup(|app| {
            let sidecar = PythonSidecar::new(app.handle());
            app.manage(AppState {
                sidecar,
                allow_close: AtomicBool::new(false),
            });
            Ok(())
        })
        .on_window_event(|window, event| {
            if let WindowEvent::CloseRequested { api, .. } = event {
                let state = window.state::<AppState>();
                if !state.allow_close.load(Ordering::SeqCst) {
                    api.prevent_close();
                    let _ = window.emit("pesforge://close-requested", ());
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            rpc_call,
            startup_db,
            force_close,
            open_in_file_manager
        ])
        .run(tauri::generate_context!())
        .expect("error while running PESForge");
}
