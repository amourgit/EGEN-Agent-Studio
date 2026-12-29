/**
 * Copyright (c) 2025 Cade Russell (Ghost Peony)
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import AuthGate from "./features/auth/AuthGate";
import ApprovalsPanel from "./features/auth/ApprovalsPanel";
import "./index.css";

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <AuthGate>
      <App />
      <ApprovalsPanel />
    </AuthGate>
  </React.StrictMode>,
);
