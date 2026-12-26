// Copyright (c) 2026 CIVITAS. Tous droits réservés.
//
// Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
// à LangConfig (MIT) dont le projet est dérivé.

/**
 * Connexion à l'API (T4.3). Le jeton est échangé contre un cookie HttpOnly : il n'est conservé ni en mémoire de la page
 * ni dans le stockage du navigateur.
 */
import { FormEvent, ReactNode, useCallback, useEffect, useState } from "react";
import { API_BASE_URL } from "../../config/api";

export const UNAUTHORIZED_EVENT = "egen:unauthorized";
const SESSION_URL = `${API_BASE_URL}/api/auth/session`;

type State = "checking" | "open" | "login" | "unreachable";

export default function AuthGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>("checking");
  const [token, setToken] = useState("");
  const [error, setError] = useState("");

  const check = useCallback(async () => {
    try {
      const response = await fetch(SESSION_URL, { credentials: "include" });
      // Backend sans cette route (antérieur à l'authentification) : ne pas bloquer l'interface.
      if (response.status === 404) return setState("open");
      if (!response.ok) return setState("unreachable");
      const session = await response.json();
      setState(session.authenticated ? "open" : "login");
    } catch {
      setState("unreachable");
    }
  }, []);

  useEffect(() => {
    void check();
    const expired = () => void check();
    window.addEventListener(UNAUTHORIZED_EVENT, expired);
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, expired);
  }, [check]);

  const signIn = async (event: FormEvent) => {
    event.preventDefault();
    setError("");
    try {
      const response = await fetch(SESSION_URL, {
        method: "POST",
        credentials: "include",
        headers: { Authorization: `Bearer ${token.trim()}` },
      });
      if (response.status === 204) {
        setToken("");
        await check();
      } else {
        setError(response.status === 429 ? "Too many attempts. Wait a minute." : "This token was refused.");
      }
    } catch {
      setError("The server cannot be reached.");
    }
  };

  if (state === "open") return <>{children}</>;
  if (state === "checking") return null;

  return (
    <main style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: 24 }}>
      {state === "unreachable" ? (
        <div role="alert">
          <p>The server cannot be reached.</p>
          <button type="button" onClick={() => void check()}>Retry</button>
        </div>
      ) : (
        <form onSubmit={signIn} style={{ display: "grid", gap: 12, width: "min(100%, 360px)" }}>
          <h1>Sign in</h1>
          <label htmlFor="egen-token">Access token</label>
          <input
            id="egen-token"
            type="password"
            autoComplete="off"
            required
            value={token}
            onChange={(event) => setToken(event.target.value)}
            style={{ padding: 8, border: "1px solid currentColor", borderRadius: 6, background: "transparent" }}
          />
          {error && <p role="alert">{error}</p>}
          <button type="submit" style={{ padding: 8, border: "1px solid currentColor", borderRadius: 6 }}>Sign in</button>
        </form>
      )}
    </main>
  );
}
