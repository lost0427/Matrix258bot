from __future__ import annotations

import random
from typing import Type

from maubot import Plugin, MessageEvent
from maubot.handlers import event
from mautrix.types import EventType, MessageType, TextMessageEventContent
from mautrix.util.config import BaseProxyConfig, ConfigUpdateHelper


API_URL = "https://cf.mb6.top/lib/api/maren.php?charset=utf-8&format=json&catalog={catalog}"
CATALOGS = ["common", "qiu", "yang"]


class Config(BaseProxyConfig):
    def do_update(self, helper: ConfigUpdateHelper) -> None:
        helper.copy("allowed_rooms")
        helper.copy("whitelist")
        helper.copy("catalog")


class Matrix258Bot(Plugin):
    async def start(self) -> None:
        self.config.load_and_update()

    @event.on(EventType.ROOM_MESSAGE)
    async def handle_message(self, evt: MessageEvent) -> None:
        # 忽略机器人自己发送的消息，避免无限循环
        if evt.sender == self.client.mxid:
            return

        # 只处理文本消息
        if evt.content.msgtype != MessageType.TEXT:
            return

        # 检查是否在允许的房间中
        allowed_rooms = self.config["allowed_rooms"]
        if allowed_rooms and evt.room_id not in allowed_rooms:
            return

        # 检查发送者是否在白名单中
        whitelist = self.config["whitelist"]
        if not whitelist or evt.sender not in whitelist:
            return

        # 选择 catalog
        catalog = self.config.get("catalog", "random")
        if catalog == "random" or catalog not in CATALOGS:
            catalog = random.choice(CATALOGS)

        # 从 API 获取内容
        url = API_URL.format(catalog=catalog)
        try:
            async with self.http.get(url) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    text = data.get("text", "获取内容失败")
                else:
                    text = f"API 请求失败 (HTTP {resp.status})"
        except Exception as e:
            self.log.warning(f"Failed to fetch from API: {e}")
            text = "获取内容失败，请稍后再试"

        content = TextMessageEventContent(msgtype=MessageType.TEXT, body=text)
        content.set_reply(evt)
        content.format = None
        content.formatted_body = None
        await self.client.send_message(evt.room_id, content)

    @classmethod
    def get_config_class(cls) -> Type[BaseProxyConfig]:
        return Config
