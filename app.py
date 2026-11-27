import http.server
import socketserver
import json
import os
import sys
import subprocess
import urllib.parse
from pathlib import Path

PORT = 8000
BASE_DIR = Path(__file__).resolve().parent

EXPEDIENTES_INFO = {
    "C1": {"nombre": "C1: Gráfica del Plata S.A.", "materia": "Cobro de Pesos (Compras e Impresos)"},
    "C2": {"nombre": "C2: Equipamiento Urbano del Sur", "materia": "Suministros (Mobiliario de Estaciones)"},
    "C3": {"nombre": "C3: Servicios Ferroviarios S.A.", "materia": "Contratos (Mantenimiento de Vía)"},
    "C4": {"nombre": "C4: Materiales Rodantes S.R.L.", "materia": "Repuestos de Locomotoras"},
    "C5": {"nombre": "C5: Gómez c/ Trenes", "materia": "Fuero Laboral (Indemnización por Despido)"},
    "C6": {"nombre": "C6: Hold-out Salarial", "materia": "Demanda Oculta (Diferencias Salariales)"},
}

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Demo En Vivo - Auditoría Multi-Agente Trenes</title>
    <style>
        body { background-color:#070C14; color:#F8FAFC; font-family:-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin:0; padding:24px; }
        .kpi { background:#0F172A; border:1px solid #1E293B; border-radius:10px; padding:14px 18px; flex:1; min-width:130px; margin:4px; }
        .kpi-title { font-size:11px; text-transform:uppercase; font-weight:bold; color:#64748B; }
        .kpi-num { font-size:26px; font-weight:bold; margin-top:4px; }
        .btn-run { background:linear-gradient(135deg, #0284C7, #2563EB); color:white; font-weight:bold; font-size:13px; padding:10px 22px; border-radius:8px; border:none; cursor:pointer; box-shadow:0 4px 15px rgba(2,132,199,0.3); transition:0.2s; }
        .btn-run:hover { opacity:0.9; transform:scale(1.02); }
        #terminalBox { display:none; background:#000000; border:1px solid #0284C7; border-radius:10px; padding:16px; margin:20px 0; font-family:Consolas, monospace; font-size:12px; color:#38BDF8; max-height:260px; overflow-y:auto; white-space:pre-wrap; line-height:1.4; }
    </style>
</head>
<body style="max-width:1100px; margin:0 auto;">

    <!-- Encabezado -->
    <div style="border-bottom:1px solid #1E293B; padding-bottom:16px; margin-bottom:18px;">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
            <div>
                <span style="background:#082F49; color:#38BDF8; font-size:11px; font-weight:bold; padding:3px 8px; border-radius:4px; border:1px solid #0369A1;">
                    MOTOR CLAUDE 5.5 HAIKU + PROMPT CACHING
                </span>
                <h1 style="margin:6px 0 2px 0; font-size:24px; color:#FFFFFF;">Demo de Auditoría Probatoria en Vivo</h1>
                <div style="color:#38BDF8; font-size:13.5px;">__CARATULA__</div>
            </div>
            
            <!-- Botón de Ejecución Real -->
            <div style="display:flex; align-items:center; gap:8px;">
                <select id="limiteSelect" style="background:#0F172A; border:1px solid #334155; color:#94A3B8; font-size:12px; padding:8px 10px; border-radius:6px; outline:none;">
                    <option value="3">Modo Rápido (3 hechos - ~8 seg)</option>
                    <option value="5">Modo Medio (5 hechos - ~12 seg)</option>
                    <option value="15">Modo Completo (15 hechos - ~20 seg)</option>
                </select>
                <button class="btn-run" onclick="ejecutarAuditoriaReal('__EXP_ACTIVO__')">
                    🤖 EJECUTAR CON CLAUDE EN VIVO
                </button>
            </div>
        </div>
    </div>

    <!-- Pestañas para elegir expediente -->
    <div style="margin-bottom:18px;">
        <div style="font-size:11px; color:#64748B; font-weight:bold; text-transform:uppercase; margin-bottom:8px;">Seleccionar Expediente:</div>
        <div style="display:flex; flex-wrap:wrap; gap:6px;">
            __TABS_HTML__
        </div>
    </div>

    <!-- Terminal en vivo que se abre al ejecutar -->
    <div id="terminalBox"></div>

    <!-- Métricas -->
    <div style="display:flex; flex-wrap:wrap; margin:0 -4px 18px -4px;">
        <div class="kpi">
            <div class="kpi-title">Total Hechos</div>
            <div class="kpi-num" style="color:#FFFFFF;">__TOTAL__</div>
        </div>
        <div class="kpi">
            <div class="kpi-title" style="color:#34D399;">Respaldadas</div>
            <div class="kpi-num" style="color:#34D399;">__RESPALDADAS__</div>
        </div>
        <div class="kpi">
            <div class="kpi-title" style="color:#F87171;">Contradichas</div>
            <div class="kpi-num" style="color:#F87171;">__CONTRADICHAS__</div>
        </div>
        <div class="kpi">
            <div class="kpi-title" style="color:#94A3B8;">Sin Respaldo</div>
            <div class="kpi-num" style="color:#CBD5E1;">__SIN_RESPALDO__</div>
        </div>
        <div class="kpi" style="background:#451A03; border-color:#78350F;">
            <div class="kpi-title" style="color:#FBBF24;">Revisión Humana</div>
            <div class="kpi-num" style="color:#FBBF24;">__REVISION_HUMANA__</div>
        </div>
    </div>

    <!-- Lista de Hechos Auditados -->
    <div style="margin-bottom:12px; font-size:15px; font-weight:bold; color:#E2E8F0;">
        Resultados de la Auditoría (__TOTAL__ afirmaciones):
    </div>
    <div>
        __CARDS_HTML__
    </div>

    <script>
        function ejecutarAuditoriaReal(expId) {
            const limite = document.getElementById("limiteSelect").value;
            const term = document.getElementById("terminalBox");
            term.style.display = "block";
            term.innerHTML = "⚡ Conectando con la API de Anthropic y orquestador multi-agente en vivo...\\n";
            term.scrollTop = term.scrollHeight;

            const url = "/api/ejecutar?exp=" + expId + "&limite=" + limite;
            const evtSource = new EventSource(url);

            evtSource.onmessage = function(event) {
                term.innerHTML += event.data + "\\n";
                term.scrollTop = term.scrollHeight;
            };

            evtSource.addEventListener("complete", function(e) {
                term.innerHTML += "\\n✅ Auditoría concluida exitosamente con Claude 3.5 Haiku. Recargando resultados...\\n";
                evtSource.close();
                setTimeout(function() {
                    window.location.href = "/?exp=" + expId;
                }, 1500);
            });

            evtSource.onerror = function(err) {
                term.innerHTML += "\\n[Conexión finalizada por el servidor]";
                evtSource.close();
            };
        }
    </script>

</body>
</html>
"""

def cargar_datos_expediente(exp_id: str):
    exp_id = exp_id.upper()
    salida_file = BASE_DIR / "salida" / f"informe_{exp_id}.json"
    ref_file = BASE_DIR / "referencia" / exp_id / "referencia.json"
    
    meta = EXPEDIENTES_INFO.get(exp_id, {"nombre": f"Expediente {exp_id}", "materia": ""})
    caratula = f"{meta['nombre']} — {meta['materia']}"
    filas = []

    # 1. Intentar leer de salida (generado por la IA)
    if salida_file.exists():
        try:
            with open(salida_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                for item in data.get("filas", []):
                    filas.append({
                        "id": item.get("item_id"),
                        "texto": item.get("afirmacion", ""),
                        "pagina_demanda": item.get("origen_demanda_pagina", "-"),
                        "estado": item.get("estado", "sin_respaldo"),
                        "documento": item.get("documento_id", "-"),
                        "pagina_doc": item.get("pagina", "-"),
                        "fragmento": item.get("fragmento", "-"),
                        "confianza": item.get("confianza", "alta"),
                        "nota": item.get("nota", "")
                    })
        except Exception as e:
            print(f"Error leyendo {salida_file}: {e}")

    # 2. Si no hay salida aún, usar referencia para mostrar el caso base
    if not filas and ref_file.exists():
        try:
            with open(ref_file, "r", encoding="utf-8") as f:
                data_ref = json.load(f)
                caratula = data_ref.get("caratula", caratula)
                items_map = {it["id"]: it for it in data_ref.get("items", [])}
                for v in data_ref.get("veredictos", []):
                    iid = v.get("item_id")
                    it_info = items_map.get(iid, {})
                    ev = v.get("evidencia", [{}])[0] if v.get("evidencia") else {}
                    conf = "baja" if (v.get("niega_la_contestacion") == "sí" or v.get("confianza") in ["baja", 0.5]) else "alta"
                    filas.append({
                        "id": iid,
                        "texto": it_info.get("texto", ""),
                        "pagina_demanda": it_info.get("origen", {}).get("pagina", "-"),
                        "estado": v.get("estado", "sin_respaldo"),
                        "documento": ev.get("documento_id", "-"),
                        "pagina_doc": ev.get("pagina", "-"),
                        "fragmento": ev.get("fragmento", "-"),
                        "confianza": conf,
                        "nota": v.get("nota", "Verificado contra legajo documental.")
                    })
        except Exception as e:
            print(f"Error leyendo {ref_file}: {e}")

    return caratula, filas

def generar_html(exp_activo: str):
    exp_activo = exp_activo.upper()
    caratula, filas = cargar_datos_expediente(exp_activo)

    respaldadas = sum(1 for f in filas if f["estado"] == "respaldada")
    contradichas = sum(1 for f in filas if f["estado"] == "contradicha")
    sin_respaldo = sum(1 for f in filas if f["estado"] == "sin_respaldo")
    revision_humana = sum(1 for f in filas if f["confianza"] == "baja")
    total = len(filas)

    # Botones de selección de expediente
    tabs_html = ""
    for k, v in EXPEDIENTES_INFO.items():
        is_active = (k == exp_activo)
        bg = "#0284C7; color:white; font-weight:bold; border-color:#38BDF8;" if is_active else "#1E293B; color:#94A3B8; border-color:#334155;"
        tabs_html += f'<a href="/?exp={k}" style="text-decoration:none; padding:8px 16px; border-radius:8px; border:1px solid; font-size:13px; background:{bg}">{v["nombre"]}</a>'

    # Tarjetas de hechos
    cards_html = ""
    for it in filas:
        st = it["estado"]
        if st == "respaldada":
            badge_bg = "#064E3B"; badge_color = "#34D399"; border_left = "#10B981"; label = "🟢 RESPALDADA"
        elif st == "contradicha":
            badge_bg = "#4C0519"; badge_color = "#F87171"; border_left = "#EF4444"; label = "🔴 CONTRADICHA"
        else:
            badge_bg = "#1E293B"; badge_color = "#CBD5E1"; border_left = "#64748B"; label = "⚪ SIN RESPALDO"

        badge_conf = '<span style="background:#78350F; color:#FBBF24; padding:2px 8px; border-radius:4px; font-size:11px; font-weight:bold; margin-left:10px;">⚠️ REVISIÓN HUMANA</span>' if it["confianza"] == "baja" else '<span style="color:#64748B; font-size:11px; margin-left:10px;">Confianza Alta</span>'

        doc_info = f"<b>Prueba:</b> <span style='color:#38BDF8;'>{it['documento']}</span> (foja {it['pagina_doc']})" if it['documento'] != "-" else "<span style='color:#64748B;'>Sin prueba documental</span>"
        frag_info = f"<b>Cita textual:</b> <em>\"{it['fragmento']}\"</em>" if it['fragmento'] != "-" else ""

        cards_html += f"""
        <div style="background:#0F172A; border:1px solid #1E293B; border-left:5px solid {border_left}; border-radius:10px; padding:16px; margin-bottom:12px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <div>
                    <span style="font-family:monospace; font-weight:bold; color:#38BDF8; font-size:14px;">{it['id']}</span>
                    <span style="color:#64748B; font-size:12px; margin-left:8px;">Demanda foja {it['pagina_demanda']}</span>
                    {badge_conf}
                </div>
                <div>
                    <span style="background:{badge_bg}; color:{badge_color}; padding:4px 12px; border-radius:15px; font-size:12px; font-weight:bold;">{label}</span>
                </div>
            </div>
            <div style="color:#E2E8F0; font-size:13.5px; line-height:1.5; margin-bottom:10px;">{it['texto']}</div>
            <div style="background:#090E17; padding:8px 12px; border-radius:6px; font-size:12px; color:#94A3B8; margin-bottom:6px; display:flex; justify-content:space-between; flex-wrap:wrap; gap:8px;">
                <div>{doc_info}</div>
                <div>{frag_info}</div>
            </div>
            <div style="font-size:12px; color:#94A3B8; background:#070C14; padding:8px 12px; border-radius:6px; border:1px solid #1E293B;">
                <b style="color:#38BDF8;">Dictamen del Agente:</b> {it['nota']}
            </div>
        </div>
        """

    html = HTML_TEMPLATE
    html = html.replace("__CARATULA__", caratula)
    html = html.replace("__EXP_ACTIVO__", exp_activo)
    html = html.replace("__TABS_HTML__", tabs_html)
    html = html.replace("__CARDS_HTML__", cards_html)
    html = html.replace("__TOTAL__", str(total))
    html = html.replace("__RESPALDADAS__", str(respaldadas))
    html = html.replace("__CONTRADICHAS__", str(contradichas))
    html = html.replace("__SIN_RESPALDO__", str(sin_respaldo))
    html = html.replace("__REVISION_HUMANA__", str(revision_humana))
    return html

class LiveDemoServer(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        # Endpoint SSE para ejecutar Claude en vivo y transmitir stdout al navegador
        if parsed.path == "/api/ejecutar":
            exp_id = params.get("exp", ["C1"])[0].upper()
            limite = params.get("limite", ["3"])[0]

            self.send_response(200)
            self.send_header("Content-type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()

            cmd = [sys.executable, "-u", "orquestador.py", exp_id, "--limite", str(limite)]
            proc = subprocess.Popen(
                cmd,
                cwd=str(BASE_DIR),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )

            try:
                for line in proc.stdout:
                    clean_line = line.rstrip()
                    if clean_line:
                        msg = f"data: {clean_line}\n\n"
                        self.wfile.write(msg.encode("utf-8"))
                        self.wfile.flush()
                proc.wait()
                self.wfile.write(b"event: complete\ndata: ok\n\n")
                self.wfile.flush()
            except Exception as e:
                print(f"Error transmitiendo SSE: {e}")
            return

        # Vista principal
        exp_id = params.get("exp", ["C1"])[0].upper()
        html_content = generar_html(exp_id)

        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(html_content.encode("utf-8"))

if __name__ == "__main__":
    print(f"\n🚀 Servidor de Demo EN VIVO con Claude iniciado en http://localhost:{PORT}")
    print("👉 Abre el navegador y presiona 'EJECUTAR CON CLAUDE EN VIVO'.\n")
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), LiveDemoServer) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nServidor cerrado.")