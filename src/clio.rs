//! Forward polled readings to a Clio historian (POST /readings).
//!
//! Mirrors the Iris bridge pattern: forwarding is optional, and a historian
//! outage must never stop the poll loop — push errors are returned for the
//! caller to log and carry on.

use crate::client::NodeValue;
use serde_json::json;

pub struct ClioForwarder {
    base_url: String,
    source: String,
    client: reqwest::Client,
}

impl ClioForwarder {
    pub fn new(base_url: &str, source: &str) -> Self {
        Self {
            base_url: base_url.trim_end_matches('/').to_string(),
            source: source.to_string(),
            client: reqwest::Client::new(),
        }
    }

    /// Push one poll cycle's readings as a batch.
    pub async fn push_batch(&self, values: &[NodeValue]) -> anyhow::Result<()> {
        let rows: Vec<serde_json::Value> = values
            .iter()
            .map(|v| {
                let (value, value_text) = match &v.value {
                    serde_json::Value::Number(n) => (n.as_f64(), None),
                    serde_json::Value::String(s) => (None, Some(s.clone())),
                    serde_json::Value::Bool(b) => (None, Some(b.to_string())),
                    serde_json::Value::Null => (None, None),
                    other => (None, Some(other.to_string())),
                };
                json!({
                    "source": self.source,
                    "tag": v.node_id,
                    "value": value,
                    "value_text": value_text,
                    "quality": if v.status.contains("Error") { "bad" } else { "good" },
                    "ts": v.timestamp,
                })
            })
            .collect();

        if rows.is_empty() {
            return Ok(());
        }

        self.client
            .post(format!("{}/readings", self.base_url))
            .json(&rows)
            .send()
            .await?
            .error_for_status()?;
        Ok(())
    }
}
