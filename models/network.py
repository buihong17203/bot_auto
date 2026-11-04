"""
Module Remote & Network: WebSocket Server/Client va REST API requests.
Tuong thich tai lieu: TOOLS_LIBS_FUNCTIONS.md (Phan 5)
"""

import asyncio
import json
import requests
import websockets

class RemoteWebSocketServer:
    def __init__(self, host: str = "0.0.0.0", port: int = 8765):
        self.host = host
        self.port = port
        self.server = None
        self.clients = set()

    async def _handler(self, websocket):
        self.clients.add(websocket)
        try:
            async for message in websocket:
                await self.on_message(websocket, message)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self.clients.remove(websocket)

    async def on_message(self, websocket, message):
        """Override ham nay de xu ly lenh dieu khien hoac du lieu tu xa"""
        pass

    async def broadcast(self, data: dict):
        """Phat tin hieu / lenh toi toan bo cac client dang ket noi"""
        if self.clients:
            msg = json.dumps(data) if isinstance(data, dict) else data
            await asyncio.gather(*[client.send(msg) for client in self.clients])

    async def start(self):
        self.server = await websockets.serve(self._handler, self.host, self.port)
        return self.server

    async def stop(self):
        if self.server:
            self.server.close()
            await self.server.wait_closed()


class RemoteWebSocketClient:
    def __init__(self, uri: str = "ws://127.0.0.1:8765"):
        self.uri = uri
        self.websocket = None

    async def connect(self):
        """Ket noi vao WebSocket Server trung gian"""
        self.websocket = await websockets.connect(self.uri)
        return self.websocket

    async def send(self, data):
        """Truyen lenh JSON hoac binary anh JPEG"""
        if self.websocket:
            msg = json.dumps(data) if isinstance(data, dict) else data
            await self.websocket.send(msg)

    async def recv(self):
        """Nhan ket qua / frame tu xa"""
        if self.websocket:
            return await self.websocket.recv()
        return None

    async def close(self):
        if self.websocket:
            await self.websocket.close()
            self.websocket = None


class HTTPClient:
    """Helper cho cac REST API call"""
    @staticmethod
    def get(url: str, headers: dict = None, params: dict = None, timeout: int = 10):
        return requests.get(url, headers=headers, params=params, timeout=timeout)

    @staticmethod
    def post(url: str, json_data: dict = None, data: dict = None, headers: dict = None, timeout: int = 10):
        return requests.post(url, json=json_data, data=data, headers=headers, timeout=timeout)
