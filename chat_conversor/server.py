"""Servidor HTTP para convertir Celsius a Fahrenheit o Kelvin con modelos Keras."""
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

MODELS = {}
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_model(unit):
    """Carga una sola vez el modelo solicitado (F o K)."""
    unit = unit.lower()
    if unit not in ("fahrenheit", "kelvin"):
        raise ValueError("Unidad no válida. Usa 'fahrenheit' o 'kelvin'.")
    if unit not in MODELS:
        import tensorflow as tf

        class CompatDense(tf.keras.layers.Dense):
            def __init__(self, *args, **kwargs):
                kwargs.pop("quantization_config", None)
                super().__init__(*args, **kwargs)

        filename = "modelo_f.h5" if unit == "fahrenheit" else "modelo_k.h5"
        # Acepta el nombre de carpeta mostrado en el proyecto del estudiante
        # y conserva compatibilidad con la carpeta singular del ZIP original.
        folder = "modelos" if os.path.isdir(os.path.join(BASE_DIR, "modelos")) else "modelo"
        model_path = os.path.join(BASE_DIR, folder, filename)
        if not os.path.isfile(model_path):
            raise FileNotFoundError(f"No se encontró el modelo: {model_path}")
        MODELS[unit] = tf.keras.models.load_model(
            model_path, custom_objects={"Dense": CompatDense}, compile=False
        )
        print(f"[INFO] Modelo {unit} cargado: {model_path}")
    return MODELS[unit]


def predict(celsius, unit):
    import numpy as np
    model = load_model(unit)
    values = np.array([[celsius]], dtype="float32")
    result = model.predict(values, verbose=0)
    return float(result[0][0])


class ConversorHandler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _serve_static(self, relative_path, content_type):
        path = os.path.join(BASE_DIR, relative_path)
        if not os.path.isfile(path):
            self._send_json(404, {"error": f"Archivo no encontrado: {relative_path}"})
            return
        with open(path, "rb") as file:
            body = file.read()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        routes = {
            "/": ("chat/index.html", "text/html; charset=utf-8"),
            "/index.html": ("chat/index.html", "text/html; charset=utf-8"),
            "/styles.css": ("chat/styles.css", "text/css; charset=utf-8"),
            "/app.js": ("chat/app.js", "application/javascript; charset=utf-8"),
        }
        if self.path in routes:
            self._serve_static(*routes[self.path])
        else:
            self._send_json(404, {"error": "Ruta no encontrada"})

    def do_POST(self):
        if self.path != "/api/convertir":
            self._send_json(404, {"error": "Ruta POST no encontrada"})
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
        except (ValueError, json.JSONDecodeError):
            self._send_json(400, {"error": "JSON inválido"})
            return

        try:
            celsius = float(data.get("celsius"))
            if not __import__("math").isfinite(celsius):
                raise ValueError
        except (TypeError, ValueError):
            self._send_json(400, {"error": '"celsius" debe ser un número finito'})
            return

        unit = str(data.get("unidad", "fahrenheit")).lower()
        if unit not in ("fahrenheit", "kelvin"):
            self._send_json(400, {"error": "Unidad no válida. Selecciona Fahrenheit o Kelvin."})
            return
        try:
            predicted = predict(celsius, unit)
        except Exception as exc:
            print(f"[ERROR] {exc}")
            self._send_json(500, {"error": f"No se pudo ejecutar el modelo: {exc}"})
            return

        symbol = "°F" if unit == "fahrenheit" else "K"
        formula = celsius * 9 / 5 + 32 if unit == "fahrenheit" else celsius + 273.15
        self._send_json(200, {
            "celsius": celsius,
            "unidad": unit,
            "simbolo": symbol,
            "resultado": round(predicted, 4),
            "formula_referencia": round(formula, 4),
        })


if __name__ == "__main__":
    host, port = "localhost", 8000
    server = HTTPServer((host, port), ConversorHandler)
    print(f"[INFO] Servidor disponible en http://{host}:{port}")
    print("[INFO] Modelos: modelos/modelo_f.h5 y modelos/modelo_k.h5")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[INFO] Servidor detenido.")
        server.server_close()
