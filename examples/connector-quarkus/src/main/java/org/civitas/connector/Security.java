// Copyright (c) 2026 CIVITAS. Tous droits réservés.
//
// Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
// à LangConfig (MIT) dont le projet est dérivé.
package org.civitas.connector;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

import io.quarkus.vertx.http.runtime.filters.Filters;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.enterprise.event.Observes;
import org.eclipse.microprofile.config.inject.ConfigProperty;

/** Contrat §2 : tout appel à /mcp sans le bon jeton reçoit 401. */
@ApplicationScoped
public class Security {

    @ConfigProperty(name = "connector.token")
    String token;

    void register(@Observes Filters filters) {
        byte[] expected = ("Bearer " + token).getBytes(StandardCharsets.UTF_8);
        filters.register(context -> {
            if (!context.normalizedPath().startsWith("/mcp")) {
                context.next();
                return;
            }
            String given = context.request().getHeader("Authorization");
            if (given != null && MessageDigest.isEqual(given.getBytes(StandardCharsets.UTF_8), expected)) {
                context.next();
            } else {
                context.response().setStatusCode(401).end("unauthorized");
            }
        }, 1000);
    }
}
