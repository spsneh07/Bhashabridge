"""Opt-in hosted restoration check with a synthetic, explicitly offline lesson."""
from app.storage import Postgres, configured_store
from evaluation.hosted_smoke import server


def run():
    store = configured_store()
    if not __debug__ or not isinstance(store, Postgres):
        raise RuntimeError("Requires hosted storage and assertions")
    store.start()
    keys = {}

    def call(path, data=None, kind="session", method="POST"):
        headers = {f"x-{kind}-key": keys[kind]} if kind in keys else {}
        response = client.request(method, path, headers=headers, json=data)
        assert response.status_code == 200, (path, response.status_code)
        return response.json()

    try:
        with server() as client:
            keys["material"] = call("materials/demo/derivative")["material_key"]
            keys["pair"] = call("questions", {"concept": "derivative"}, "material")["pair_key"]
            keys["session"] = call("sessions", {"mode": "mock", "language": "en"}, "pair")["session_key"]
            for step, text in [("start", ""), ("application", "2t at 3 gives 6 m/s"),
                               ("reveal", ""), ("terminology", "integral"),
                               ("evaluate", ""), ("continue", "")]:
                call("sessions/" + step, {"text": text} if text else None)
            call("learning/select", {"choice": "both", "format": "story"})
            story = call("learning/personaclass", {"format": "story"})
            call("learning/switch", {"format": "visual"})
            call("learning/finish", {"mode": "visual"})
            call("learning/termbridge")
            before = call("learning/finish", {"mode": "term_only"})
            assert before["canStart"] and before["format"] == "visual"
        with server() as client:
            after = call("learning/workspace", method="GET")
            assert after == before and after["selected"] == "both"
            assert call("learning/switch", {"format": "story"}) == story
            assert call("learning/workspace/start")["stage"] == "bridgeback"
        with server() as client:
            active = call("learning/workspace", method="GET")
            assert set(active) == {"stage", "assessment"}
            assert active["assessment"]["state"] == "APPLICATION_PENDING"
            print("PASS two FastAPI restarts, cached lessons, format, explicit completion and isolated transfer")
    finally:
        try:
            for kind, key in reversed(keys.items()):
                store.delete(kind, key)
        finally:
            store.close()


if __name__ == "__main__":
    run()
