// Copyright (c) 2026 CIVITAS. Tous droits réservés.
//
// Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
// à LangConfig (MIT) dont le projet est dérivé.

/** Actions en attente d'une décision humaine (T4.6). Masqué s'il n'y en a pas ou si le jeton n'a pas ce droit. */
import { useCallback, useEffect, useState } from "react";
import { API_BASE_URL } from "../../config/api";

type Approval = { id: string; tool: string; risk: string; arguments: unknown; requested_by: string };

export default function ApprovalsPanel() {
  const [items, setItems] = useState<Approval[]>([]);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/v1/approvals?state=pending`, { credentials: "include" });
      setItems(response.ok ? (await response.json()).items : []);
    } catch {
      /* réessayé au prochain passage */
    }
  }, []);

  useEffect(() => {
    void load();
    const timer = window.setInterval(() => void load(), 4000);
    return () => window.clearInterval(timer);
  }, [load]);

  const decide = async (id: string, decision: "approve" | "reject") => {
    setError("");
    const response = await fetch(`${API_BASE_URL}/v1/approvals/${id}`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ decision }),
    });
    if (!response.ok) setError("The decision was not recorded.");
    await load();
  };

  if (items.length === 0) return null;
  return (
    <aside
      role="alertdialog"
      aria-label="Actions waiting for approval"
      style={{ position: "fixed", right: 16, bottom: 16, zIndex: 9999, width: "min(92vw, 420px)", maxHeight: "60vh",
        overflow: "auto", padding: 16, borderRadius: 8, border: "1px solid currentColor", background: "Canvas",
        color: "CanvasText" }}
    >
      <strong>Waiting for your approval ({items.length})</strong>
      {error && <p role="alert">{error}</p>}
      {items.map((item) => (
        <div key={item.id} style={{ marginTop: 12, borderTop: "1px solid currentColor", paddingTop: 8 }}>
          <div>{item.tool} — {item.risk}, requested by {item.requested_by}</div>
          <pre style={{ whiteSpace: "pre-wrap", wordBreak: "break-word", fontSize: 12 }}>
            {JSON.stringify(item.arguments, null, 2)}
          </pre>
          <button type="button" onClick={() => void decide(item.id, "approve")} style={{ marginRight: 8 }}>Approve</button>
          <button type="button" onClick={() => void decide(item.id, "reject")}>Reject</button>
        </div>
      ))}
    </aside>
  );
}
