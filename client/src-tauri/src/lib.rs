//! Catalyst Inventory desktop shell.
//!
//! The app is the Vue client in a Tauri webview. It talks to the existing
//! FastAPI backend over HTTP (http://localhost:8001/api by default), so there
//! are no Tauri commands here: the Rust side only creates the window and wires
//! the plugins.

use tauri::{Builder, Runtime};

/// Adds the plugins to a builder. Generic over the runtime so the unit tests
/// can run the same setup on Tauri's mock runtime without opening a window.
pub fn configure<R: Runtime>(builder: Builder<R>) -> Builder<R> {
    builder.setup(|app| {
        if cfg!(debug_assertions) {
            app.handle().plugin(
                tauri_plugin_log::Builder::default()
                    .level(log::LevelFilter::Info)
                    .build(),
            )?;
        }
        // Agent-driving MCP bridge, only with `--features mcp-bridge`. Its
        // capability is added here, not in capabilities/: tauri-build checks
        // that directory against the compiled plugins, so a static file
        // naming mcp-bridge:default breaks every build with the feature off.
        // Bound to 127.0.0.1 because it can drive the app.
        #[cfg(feature = "mcp-bridge")]
        {
            use tauri::Manager;
            app.handle()
                .add_capability(include_str!("../mcp-bridge.capability.json"))?;
            app.handle().plugin(
                tauri_plugin_mcp_bridge::Builder::new()
                    .bind_address("127.0.0.1")
                    .build(),
            )?;
        }
        Ok(())
    })
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    configure(tauri::Builder::default())
        .run(tauri::generate_context!())
        .expect("error while running Catalyst Inventory");
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::Value;

    fn read_json(path: &str) -> Value {
        let full = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join(path);
        let text = std::fs::read_to_string(&full)
            .unwrap_or_else(|e| panic!("read {}: {e}", full.display()));
        serde_json::from_str(&text).unwrap_or_else(|e| panic!("parse {}: {e}", full.display()))
    }

    /// The builder and its setup hook run on the mock runtime: plugins
    /// register without error and the app reaches a built state.
    #[test]
    fn builder_builds_on_the_mock_runtime() {
        let app = configure(tauri::test::mock_builder())
            .build(tauri::test::mock_context(tauri::test::noop_assets()))
            .expect("the configured builder must build");
        drop(app);
    }

    #[test]
    fn config_names_the_product_and_identifier() {
        let conf = read_json("tauri.conf.json");
        assert_eq!(conf["productName"], "Catalyst Inventory");
        assert_eq!(conf["identifier"], "com.spillwave.catalyst-inventory");
        assert_eq!(conf["build"]["frontendDist"], "../dist");
        // 3000 belongs to the web frontend; the desktop dev server must not collide.
        assert_eq!(conf["build"]["devUrl"], "http://localhost:1420");
        assert_eq!(conf["app"]["windows"][0]["label"], "main");
    }

    /// Without connect-src for the backend, every API call fails in the
    /// webview while the same build works in a browser.
    #[test]
    fn csp_lets_the_webview_reach_the_backend() {
        let conf = read_json("tauri.conf.json");
        for key in ["csp", "devCsp"] {
            let csp = conf["app"]["security"][key].as_str().unwrap_or_default();
            let connect = csp
                .split(';')
                .map(str::trim)
                .find(|d| d.starts_with("connect-src"))
                .unwrap_or_else(|| panic!("{key} has no connect-src"));
            assert!(connect.contains("http://localhost:8001"), "{key}: {connect}");
            assert!(connect.contains("ipc:"), "{key}: {connect}");
        }
    }

    /// The bridge capability must stay out of capabilities/ (see configure),
    /// and only the MCP config turns on withGlobalTauri.
    #[test]
    fn mcp_bridge_is_opt_in() {
        let cap = read_json("mcp-bridge.capability.json");
        assert_eq!(cap["permissions"][0], "mcp-bridge:default");
        let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("capabilities");
        for entry in std::fs::read_dir(dir).unwrap() {
            let text = std::fs::read_to_string(entry.unwrap().path()).unwrap();
            assert!(!text.contains("mcp-bridge"), "mcp-bridge leaked into capabilities/");
        }
        assert!(read_json("tauri.conf.json")["app"]["withGlobalTauri"].is_null());
        assert_eq!(read_json("tauri.mcp.conf.json")["app"]["withGlobalTauri"], true);
    }
}
