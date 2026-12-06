export interface AppConfig {
  game_dir: string;
  database: string;
  pes2015_dir: string;
  pes2019_dir: string;
  pes5_dir: string;
  pes6_dir: string;
  backups_dir: string;
  max_backups: number;
  theme: string;
  mode: string;
  window: string;
  hide_blank_slots: boolean;
  recent_databases: RecentDb[];
}

export interface RecentDb {
  path: string;
  name: string;
  vintage: string;
  label: string;
}

export interface PaletteChoice {
  id: string;
  label: string;
}

export interface ConfigAndTheme {
  config: AppConfig;
  effective_mode: "dark" | "light";
  palette: string;
  palettes: PaletteChoice[];
  tokens: Record<string, string>;
}

export interface AppState {
  loaded: boolean;
  vintage: string;
  vintage_label: string;
  short_label: string;
  source: string;
  source_name: string;
  game_dir: string;
  total_players: number;
  dirty_count: number;
  dirty_players: number;
  checked_count: number;
  can_undo: boolean;
  can_redo: boolean;
  undo_desc: string;
  redo_desc: string;
  edit_saves: string[];
  not_read_note: string;
}

export interface DiscoveredInstall {
  vintage: string;
  label: string;
  short_label: string;
  path: string;
  filename: string;
  game_dir: string;
}

export interface DiscoverResult {
  installs: DiscoveredInstall[];
  recent: RecentDb[];
  edit_saves: string[];
  start_folder: string;
}

export interface ProbeResult {
  path: string;
  is_dir: boolean;
  details: string[];
  can_load: boolean;
  target: string;
  target_name: string;
  vintage: string;
  vintage_label: string;
}

export interface PlayerListItem {
  index: number;
  pid: number;
  name: string;
  club: string;
  squad_number: number;
  pos: string;
  pos_group: "GK" | "DEF" | "MID" | "FWD";
  ovr: number;
  ovr_tier: number;
  edited: boolean;
  checked: boolean;
}

export interface QueryPlayersResult {
  total: number;
  filtered: number;
  offset: number;
  items: PlayerListItem[];
  checked_count: number;
}

export interface BulkFieldInfo {
  label: string;
  min: number;
  max: number;
}

export interface RadarPoint {
  axis: string;
  value: number;
}

export interface AbilityField {
  label: string;
  value: number;
  original: number | null;
  min: number;
  max: number;
  tier: number;
  edited: boolean;
}

export interface AbilityGroup {
  name: string;
  avg: number;
  avg_tier: number;
  fields: AbilityField[];
}

export interface NameSlot {
  label: string;
  key: string;
  slot: string;
  value: string;
  original: string | null;
  edited: boolean;
}

export interface ChoiceItem {
  value: number;
  label: string;
}

export interface BioField {
  key: string;
  label: string;
  kind: "number" | "choice" | "country";
  value: number;
  original: number | null;
  min: number;
  max: number;
  choices: ChoiceItem[] | null;
  edited: boolean;
}

export interface SkillChip {
  key: string;
  label: string;
  active: boolean;
  edited: boolean;
}

export interface PlayerDetail {
  index: number;
  pid: number;
  name: string;
  shirt: string;
  japanese: string;
  name_limit: number;
  name_slots: NameSlot[];
  club: string;
  squad_number: number;
  nationality_code: number;
  nationality_name: string;
  height: number;
  weight: number;
  age: number;
  foot: string;
  ovr: number;
  ovr_tier: number;
  original_ovr: number | null;
  position: number;
  position_name: string;
  position_group: "GK" | "DEF" | "MID" | "FWD";
  position_edited: boolean;
  original_position_name: string | null;
  position_names: ChoiceItem[];
  playable_positions: Record<string, number>;
  radar: RadarPoint[];
  original_radar: RadarPoint[] | null;
  ability_groups: AbilityGroup[];
  bio: BioField[];
  skills: SkillChip[];
  com_styles: SkillChip[];
  dirty_count: number;
}

export interface BackupEntry {
  base: string;
  name: string;
  kind: string;
  cpk: string;
  cpk_name: string;
  table: string;
  stamp: string;
  mode: string;
  file_size: number;
}

export interface ChangeReportEntry {
  name: string;
  path: string;
}

export interface SaveResult {
  ok: boolean;
  written: string[];
  failed: string[];
  nothing_to_save?: boolean;
  players_saved?: number;
  backup_dir?: string;
  pruned?: number;
  report_path?: string;
  game_running?: boolean;
  edit_saves?: string[];
  state: AppState;
}
