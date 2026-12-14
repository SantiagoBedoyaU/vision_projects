"""Sonido y voz sin bloquear el video (Windows). En otros sistemas imprime el aviso."""
import base64
import os
import subprocess
import sys
import threading

TIMEOUT_VOZ_S = 15

# Selecciona la primera voz instalada con cultura es-*; si no hay, la de defecto.
_PS_VOZ = (
    "$ProgressPreference = 'SilentlyContinue'; "
    "Add-Type -AssemblyName System.Speech; "
    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
    "$v = $s.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'es-*' } "
    "| Select-Object -First 1; "
    "if ($v) { $s.SelectVoice($v.VoiceInfo.Name) }; "
)


def _comando_voz(texto, depurar=False):
    """Script de PowerShell codificado en base64 (UTF-16LE): inmune a comillas de cualquier tipo.

    El texto va como literal here-string con comillas simples, que solo termina con una línea '\'@'.
    """
    texto = texto.replace("\r", " ").replace("\n", " ")
    guion = _PS_VOZ
    if depurar:
        guion += "[Console]::Error.WriteLine('Voz: ' + $s.Voice.Name); "
    guion += "$t = @'\n" + texto.replace("'@", "' @") + "\n'@; $s.Speak($t)"
    return base64.b64encode(guion.encode("utf-16-le")).decode("ascii")


class Alertas:
    def __init__(self, sonido=True, voz=True):
        self.sonido = sonido
        self.voz = voz
        self.hilo = None

    def avisar(self, mensaje, grave=False):
        print(f"ALERTA: {mensaje}")
        if self.hilo and self.hilo.is_alive():
            return  # no encimar avisos
        self.hilo = threading.Thread(target=self._emitir, args=(mensaje, grave), daemon=True)
        self.hilo.start()

    def _emitir(self, mensaje, grave):
        if sys.platform != "win32":
            return
        try:
            if self.sonido:
                import winsound
                for _ in range(3 if grave else 1):
                    winsound.Beep(2000 if grave else 1200, 300)
            if self.voz:
                subprocess.run(
                    ["powershell", "-NoProfile", "-EncodedCommand",
                     _comando_voz(mensaje, bool(os.environ.get("MONITOR_DEBUG_VOZ")))],
                    check=False, timeout=TIMEOUT_VOZ_S,
                )
        except Exception as e:  # incluye TimeoutExpired: el hilo no debe morir ni colgarse
            print(f"Aviso sonoro/voz falló: {e}", file=sys.stderr)
