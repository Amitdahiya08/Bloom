"""Stage 4: Live updates over WebSockets with Django Channels (in-memory channel layer)."""
import asyncio

from asgiref.sync import async_to_sync, sync_to_async
from django.conf import settings

from bloom_test import BloomTestCase

NOW = 1_900_001_000.0


class LiveTests(BloomTestCase):
    def setUp(self):
        self.attr("spotlight.redis_client", "get_redis")().flushdb()
        self.Creator = self.model("spotlight", "Creator")
        self.Post = self.model("spotlight", "Post")
        self.Follow = self.model("spotlight", "Follow")
        self.mina = self.Creator.objects.create(handle="mina", display_name="Mina Makes")
        self.tara = self.Creator.objects.create(handle="tara", display_name="Tara")
        self.zoe = self.Creator.objects.create(handle="zoe", display_name="Zoe")

    # ---- helpers: open a socket on the real ASGI app, the way a browser would -----------

    def application(self):
        return self.attr("studio.asgi", "application")

    async def open(self, handle):
        from channels.testing import WebsocketCommunicator

        socket = WebsocketCommunicator(self.application(), f"/ws/spotlight/{handle}/", headers=[(b"origin", b"http://localhost")])
        connected, _ = await socket.connect(timeout=2)
        if not connected:
            self.fail(
                f"The WebSocket /ws/spotlight/{handle}/ was refused. Check spotlight/routing.py, that the "
                "consumer calls accept(), and that studio/asgi.py routes \"websocket\" to URLRouter(websocket_urlpatterns)."
            )
        return socket

    async def receive(self, socket, what):
        try:
            return await socket.receive_json_from(timeout=2)
        except asyncio.TimeoutError:
            self.fail(f"The socket was open but no message arrived for {what}.")

    def run_async(self, scenario):
        async_to_sync(scenario)()

    # ---- the checks -----------------------------------------------------------------------

    def test_01_channels_settings(self):
        """Channels is installed, ASGI_APPLICATION points at studio.asgi, and the local layer is in-memory"""
        self.assertIn("channels", settings.INSTALLED_APPS, 'Add "channels" to INSTALLED_APPS.')
        self.assertEqual(
            getattr(settings, "ASGI_APPLICATION", None), "studio.asgi.application",
            'Set ASGI_APPLICATION = "studio.asgi.application" in studio/settings.py.',
        )
        backend = getattr(settings, "CHANNEL_LAYERS", {}).get("default", {}).get("BACKEND")
        self.assertEqual(
            backend, "channels.layers.InMemoryChannelLayer",
            "With SPOTLIGHT_REDIS_URL empty, CHANNEL_LAYERS should use channels.layers.InMemoryChannelLayer "
            f"(Bloom's checks never talk to a real Redis). It uses {backend!r}.",
        )

    def test_02_socket_connects(self):
        """A WebSocket to /ws/spotlight/<handle>/ connects through studio/asgi.py"""

        async def scenario():
            socket = await self.open("mina")
            await socket.disconnect()

        self.run_async(scenario)

    def test_03_push_reaches_the_socket(self):
        """live.push(handle, payload) delivers the payload to that creator's open socket"""
        push = self.attr("spotlight.live", "push")

        async def scenario():
            socket = await self.open("mina")
            try:
                await sync_to_async(push)("mina", {"type": "hello", "from": "bloom"})
                message = await self.receive(socket, 'live.push("mina", ...)')
                self.assertEqual(
                    message, {"type": "hello", "from": "bloom"},
                    "The socket should receive exactly the payload passed to push(). Check the group name in "
                    'connect() matches group_for(handle), and that the handler for type "live.event" sends event["payload"].',
                )
            finally:
                await socket.disconnect()

        self.run_async(scenario)

    def test_04_followers_hear_about_new_posts(self):
        """fan_out_new_post pushes a new_post message to each follower's socket, and only theirs"""
        fan_out = self.attr("spotlight.tasks", "fan_out_new_post")
        self.Follow.objects.create(follower=self.tara, creator=self.mina)
        post = self.Post.objects.create(creator=self.mina, title="Live drop")

        async def scenario():
            tara, zoe = await self.open("tara"), await self.open("zoe")
            try:
                await sync_to_async(fan_out)(post.id)
                message = await self.receive(tara, "Tara's new_post notification")
                expected = {"type": "new_post", "post_id": post.id, "title": "Live drop", "creator": "mina"}
                self.assertEqual(message, expected, f"Tara's socket should receive {expected}. Got {message}.")
                self.assertTrue(
                    await zoe.receive_nothing(timeout=0.1),
                    "Zoe does not follow Mina but her socket got a message. Push only to followers' groups.",
                )
            finally:
                await tara.disconnect()
                await zoe.disconnect()

        self.run_async(scenario)

    def test_05_creator_sees_activity_live(self):
        """process_event pushes an activity message to the post creator's socket"""
        process_event = self.attr("spotlight.tasks", "process_event")
        post = self.Post.objects.create(creator=self.mina, title="Reel")

        async def scenario():
            socket = await self.open("mina")
            try:
                await sync_to_async(process_event)(post.id, "like", NOW)
                message = await self.receive(socket, "the like on Mina's post")
                expected = {"type": "activity", "post_id": post.id, "kind": "like"}
                self.assertEqual(message, expected, f"Mina's socket should receive {expected}. Got {message}.")
            finally:
                await socket.disconnect()

        self.run_async(scenario)
