import asyncio
import json
import threading
import time
import websockets
from UsingLLMs import UseLLM

WS_URL = "wss://servidorsiga.onrender.com"

class SIGAClienteIA:
    def __init__(self, llm: UseLLM):
        self.llm = llm
        # Carga Gemma-2b-it (ID 1) una sola vez al iniciar
        self.llm.set_model(1)
        self.ws_loop = None
        self.ws_socket = None

    async def _enviar_ws(self, payload: dict):
        if self.ws_socket is not None:
            await self.ws_socket.send(json.dumps(payload))

    def enviar_respuesta_ia(self, numero_control: str, chat_id_telegram: str, texto: str):
        if self.ws_loop is None or self.ws_socket is None:
            return
        payload = {
            "tipo": "respuesta_ia",
            "numero_control": str(numero_control),
            "chat_id_telegram": str(chat_id_telegram),
            "respuesta": texto.strip(),
        }
        fut = asyncio.run_coroutine_threadsafe(self._enviar_ws(payload), self.ws_loop)
        fut.result(timeout=15)

    def _procesar_consulta_ia(self, evento: dict):
        prompt = str(evento.get("prompt", "")).strip()
        num_control = str(evento.get("numero_control", "")).strip()
        chat_id = str(evento.get("chat_id_telegram", "")).strip()

        if not prompt:
            return

        print(f"[IA] Generando respuesta con Gemma para control={num_control}...")
        respuesta = self.llm.generate_text(prompt)
        self.enviar_respuesta_ia(num_control, chat_id, respuesta)
        print(f"[IA] Respuesta enviada al servidor para chat_id={chat_id}")

    async def _loop_ws(self):
        while True:
            try:
                async with websockets.connect(WS_URL, ping_interval=20, ping_timeout=20) as ws:
                    self.ws_socket = ws
                    await ws.send(json.dumps({
                        "tipo": "identificar",
                        "modulo": "desktop",
                    }))
                    print("[WS] Conectado e identificado como desktop.")

                    async for raw in ws:
                        try:
                            evento = json.loads(raw)
                        except json.JSONDecodeError:
                            continue

                        if evento.get("tipo") == "consulta_ia":
                            threading.Thread(
                                target=self._procesar_consulta_ia,
                                args=(evento,),
                                daemon=True,
                            ).start()
            except Exception as e:
                self.ws_socket = None
                print(f"[WS DESCONECTADO] {e} -> Reintentando en 5s...")
                await asyncio.sleep(5)

    def iniciar_ws(self):
        def _runner():
            self.ws_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.ws_loop)
            self.ws_loop.run_until_complete(self._loop_ws())

        threading.Thread(target=_runner, daemon=True).start()

    def execute(self):
        self.iniciar_ws()
        while True:
            # Aquí puedes mantener tu ciclo por estados (0, 1, 2) de QRs
            time.sleep(5)


if __name__ == "__main__":
    llm = UseLLM()
    app = SIGAClienteIA(llm)
    app.execute()