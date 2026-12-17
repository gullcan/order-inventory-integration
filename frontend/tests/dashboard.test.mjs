import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as delay } from "node:timers/promises";
import test from "node:test";

test("production pages render inventory, valuation and assistant states", async (t) => {
    const requests = [];
    const backend = createServer((request, response) => {
        requests.push(request.url);
        response.setHeader("Content-Type", "application/json");
        if (request.url.startsWith("/dashboard/products")) {
            response.end(JSON.stringify({ items: [], has_next: false }));
        } else if (request.url === "/dashboard/orders/42/valuation") {
            response.end(JSON.stringify({ original_total: "5.00", currency: "EUR", euro_total: "5.00",
                rate: "1", order_date: "2024-01-05", effective_date: "2024-01-05" }));
        } else {
            response.writeHead(404).end();
        }
    });
    backend.listen(0, "127.0.0.1");
    await once(backend, "listening");
    t.after(() => backend.close());
    const probe = createServer();
    probe.listen(0, "127.0.0.1");
    await once(probe, "listening");
    const port = probe.address().port;
    await new Promise((resolve) => probe.close(resolve));
    const child = spawn(process.execPath, ["node_modules/next/dist/bin/next", "start", "-H", "127.0.0.1", "-p", String(port)], {
        env: { ...process.env, API_BASE_URL: `http://127.0.0.1:${backend.address().port}` },
        stdio: "ignore",
    });
    t.after(() => { child.kill(); });
    const url = `http://127.0.0.1:${port}`;
    for (let attempt = 0; attempt < 80; attempt++) {
        try { await fetch(url + "/assistant"); break; }
        catch { await delay(100); }
    }
    for (const [path, expected] of [
        ["/assistant", "Operations question"],
        ["/inventory?q=fixture", "No products found"],
        ["/orders/valuation?order=42", "Order recorded in EUR."],
        ["/orders/valuation?order=invalid", "A historical valuation is unavailable"],
    ]) {
        const response = await fetch(url + path);
        assert.equal(response.status, 200, path);
        assert.ok((await response.text()).includes(expected), path);
    }
    assert.ok(requests.some((path) => path.startsWith("/dashboard/products") && path.includes("q=fixture")));
    assert.equal(requests.filter((path) => path.endsWith("/valuation")).length, 1);
});
