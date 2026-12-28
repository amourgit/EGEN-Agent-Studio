// Copyright (c) 2026 CIVITAS. Tous droits réservés.
//
// Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
// à LangConfig (MIT) dont le projet est dérivé.
package org.civitas.connector;

import java.util.Map;

import jakarta.ws.rs.GET;
import jakarta.ws.rs.Path;

/** Contrat §4. La version doit être celle du manifeste. */
@Path("/health")
public class Health {

    @GET
    public Map<String, String> health() {
        return Map.of("status", "healthy", "version", "1.0.0");
    }
}
