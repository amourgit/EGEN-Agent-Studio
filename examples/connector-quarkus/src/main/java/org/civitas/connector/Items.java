// Copyright (c) 2026 CIVITAS. Tous droits réservés.
//
// Ce fichier fait partie d'EGEN Agent Studio. Voir NOTICE pour l'attribution
// à LangConfig (MIT) dont le projet est dérivé.
package org.civitas.connector;

import java.time.Instant;
import java.time.format.DateTimeParseException;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ConcurrentSkipListMap;
import java.util.function.Function;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import io.quarkiverse.mcp.server.Tool;
import io.quarkiverse.mcp.server.ToolArg;
import io.vertx.core.http.HttpServerRequest;
import jakarta.inject.Inject;
import jakarta.inject.Singleton;

/**
 * Carnet de fiches en mémoire respectant egen.connector/v1. Pour une vraie application : remplacer les deux tables par
 * votre service métier et un stockage durable des clés d'idempotence.
 */
@Singleton
public class Items {

    private static final int PAGE = 2;

    private final ConcurrentSkipListMap<String, String> items = new ConcurrentSkipListMap<>();
    private final Map<String, String> replies = new ConcurrentHashMap<>();

    @Inject
    ObjectMapper json;

    @Inject
    HttpServerRequest request;

    @Tool(name = "list_items", description = "Liste les fiches, par pages")
    String listItems(@ToolArg(description = "Curseur", required = false, defaultValue = "") String cursor) {
        List<String> names = List.copyOf(items.tailMap(cursor, false).keySet());
        List<String> page = names.subList(0, Math.min(PAGE, names.size()));
        Map<String, Object> body = envelope(page.stream().map(n -> Map.of("name", n, "note", items.get(n))).toList());
        body.put("next_cursor", names.size() > PAGE ? page.get(page.size() - 1) : null);
        return write(body);
    }

    @Tool(name = "create_item", description = "Crée une fiche dans le carnet")
    String createItem(@ToolArg(description = "Nom") String name,
            @ToolArg(description = "Note", required = false, defaultValue = "") String note) {
        return once(apply -> {
            boolean exists = apply ? items.putIfAbsent(name, note) != null : items.containsKey(name);
            return exists ? error("already_exists", "An item with this name exists.", "conflict") : done(name, apply);
        });
    }

    @Tool(name = "delete_item", description = "Supprime une fiche du carnet")
    String deleteItem(@ToolArg(description = "Nom") String name) {
        return once(apply -> {
            boolean found = apply ? items.remove(name) != null : items.containsKey(name);
            return found ? done(name, apply) : error("not_found", "No item with this name.", "client");
        });
    }

    /** Échéance, simulation et idempotence : même clé, même réponse, un seul effet. */
    private String once(Function<Boolean, String> action) {
        String deadline = request.getHeader("X-Egen-Deadline");
        if (deadline != null && expired(deadline)) {
            return error("deadline_exceeded", "Deadline passed; nothing was done.", "client");
        }
        if ("true".equals(request.getHeader("X-Egen-Dry-Run"))) {
            return action.apply(false);
        }
        String key = request.getHeader("Idempotency-Key");
        return key == null ? action.apply(true) : replies.computeIfAbsent(key, k -> action.apply(true));
    }

    private static boolean expired(String deadline) {
        try {
            return Instant.parse(deadline).isBefore(Instant.now());
        } catch (DateTimeParseException e) {
            return true; // échéance illisible : ne rien faire
        }
    }

    private static Map<String, Object> envelope(Object data) {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("status", "ok");
        body.put("data", data);
        return body;
    }

    private String done(String name, boolean applied) {
        Map<String, Object> body = envelope(Map.of("name", name));
        body.put("dry_run", !applied);
        return write(body);
    }

    private String error(String code, String message, String category) {
        return write(Map.of("status", "error",
                "error", Map.of("code", code, "message", message, "category", category, "retryable", false)));
    }

    private String write(Object body) {
        try {
            return json.writeValueAsString(body);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException(e);
        }
    }
}
