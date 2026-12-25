"""
Coleta de dados do PC pro dashboard.
 - psutil: CPU %, por nucleo, frequencia, RAM, disco, rede, uptime.
 - LibreHardwareMonitor (opcional): temperaturas / clocks / GPU via o "Remote Web Server"
   dele (Options > Remote Web Server, porta 8085). Se nao estiver rodando, os campos ficam None.
"""
import json
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Optional

import psutil

LHM_URL = "http://localhost:8085/data.json"
LHM_RETRY_S = 5  # se o LHM nao responder (ex.: PC carregado abrindo jogo), tenta de novo em 5 s
# Vigia: o LHM as vezes fecha sozinho (ex.: crash no driver da AMD) e nada o religa ate reiniciar o PC.
# Se ficar fora por LHM_DOWN_S e o processo nao existir, roda a tarefa que o proprio LHM cria
# em Options > Run On Windows Startup. Sem a tarefa, nao faz nada.
LHM_TASK = "LibreHardwareMonitor"
LHM_DOWN_S = 60
LHM_RESTART_EVERY_S = 180  # nao insiste mais que isso


def _lhm_running() -> bool:
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == "librehardwaremonitor.exe":
                return True
        except (psutil.Error, AttributeError):
            continue
    return False


def _start_lhm_task() -> bool:
    import subprocess
    try:
        r = subprocess.run(["schtasks", "/Run", "/TN", LHM_TASK], capture_output=True, timeout=10,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return r.returncode == 0
    except Exception:
        return False


def _vram_total_registry() -> Optional[float]:
    """VRAM total (MB) da maior placa de video, pelo registro do Windows (nao depende do LHM)."""
    try:
        import winreg
        base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
        best = 0
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as k:
            for i in range(winreg.QueryInfoKey(k)[0]):
                try:
                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as sub:
                        val, _ = winreg.QueryValueEx(sub, "HardwareInformation.qwMemorySize")
                        best = max(best, int(val))
                except (OSError, ValueError, TypeError):
                    continue
        return best / 2**20 if best else None
    except Exception:
        return None


@dataclass
class Stats:
    cpu_pct: float = 0.0
    cpu_per_core: list = field(default_factory=list)
    cpu_freq_mhz: float = 0.0
    cpu_temp: Optional[float] = None
    gpu_pct: Optional[float] = None
    gpu_temp: Optional[float] = None
    gpu_hotspot: Optional[float] = None
    gpu_memtemp: Optional[float] = None
    gpu_mem_used_mb: Optional[float] = None
    gpu_mem_total_mb: Optional[float] = None
    ram_pct: float = 0.0
    ram_used_gb: float = 0.0
    ram_total_gb: float = 0.0
    disk_pct: float = 0.0
    disk_read_kbs: float = 0.0
    disk_write_kbs: float = 0.0
    net_up_kbs: float = 0.0
    net_down_kbs: float = 0.0
    uptime_s: float = 0.0
    lhm_ok: bool = False


class Collector:
    def __init__(self, disk: str = "C:\\", lhm_url: str = LHM_URL):
        self.disk = disk
        self.lhm_url = lhm_url
        self._last_t = time.time()
        self._last_net = psutil.net_io_counters()
        self._last_disk = psutil.disk_io_counters()
        self._lhm_fail_until = 0.0
        self._lhm_down_since = None   # quando o LHM parou de responder
        self._lhm_restart_t = 0.0     # ultima vez que o vigia tentou religar
        self._vram_total_mb = _vram_total_registry()  # o total nunca muda: guarda pra nao depender do LHM
        psutil.cpu_percent(percpu=True)  # primeira chamada so inicializa
        try:  # uso de GPU / VRAM pelos contadores do Windows (nao precisa de programa extra)
            from gpupdh import GpuCounters
            self._gpu = GpuCounters()
        except Exception:
            self._gpu = None

    def read(self) -> Stats:
        s = Stats()
        now = time.time()
        dt = max(now - self._last_t, 1e-3)

        s.cpu_per_core = psutil.cpu_percent(percpu=True)
        s.cpu_pct = sum(s.cpu_per_core) / max(len(s.cpu_per_core), 1)
        f = psutil.cpu_freq()
        s.cpu_freq_mhz = f.current if f else 0.0

        vm = psutil.virtual_memory()
        s.ram_pct = vm.percent
        s.ram_used_gb = (vm.total - vm.available) / 2**30
        s.ram_total_gb = vm.total / 2**30

        s.disk_pct = psutil.disk_usage(self.disk).percent
        dio = psutil.disk_io_counters()
        if dio and self._last_disk:
            s.disk_read_kbs = (dio.read_bytes - self._last_disk.read_bytes) / dt / 1024
            s.disk_write_kbs = (dio.write_bytes - self._last_disk.write_bytes) / dt / 1024
        self._last_disk = dio

        nio = psutil.net_io_counters()
        s.net_up_kbs = (nio.bytes_sent - self._last_net.bytes_sent) / dt / 1024
        s.net_down_kbs = (nio.bytes_recv - self._last_net.bytes_recv) / dt / 1024
        self._last_net = nio

        s.uptime_s = now - psutil.boot_time()
        self._last_t = now

        self._read_lhm(s)
        if s.gpu_mem_total_mb:
            self._vram_total_mb = s.gpu_mem_total_mb
        else:
            s.gpu_mem_total_mb = self._vram_total_mb
        if self._gpu is not None and (s.gpu_pct is None or s.gpu_mem_used_mb is None):
            pct, vram = self._gpu.read()
            if s.gpu_pct is None:
                s.gpu_pct = pct
            if s.gpu_mem_used_mb is None:
                s.gpu_mem_used_mb = vram
        return s

    # ---- LibreHardwareMonitor ----------------------------------------------
    def _watchdog(self, now: float):
        """Religa o LHM se ele estiver fora ha LHM_DOWN_S e o processo nao existir (fica em segundo plano)."""
        if now - self._lhm_down_since < LHM_DOWN_S or now - self._lhm_restart_t < LHM_RESTART_EVERY_S:
            return
        self._lhm_restart_t = now

        def run():
            if not _lhm_running():
                _start_lhm_task()
        import threading
        threading.Thread(target=run, daemon=True).start()

    def _read_lhm(self, s: Stats):
        if time.time() < self._lhm_fail_until:
            return
        try:
            with urllib.request.urlopen(self.lhm_url, timeout=0.5) as r:
                data = json.load(r)
        except Exception:
            now = time.time()
            self._lhm_fail_until = now + LHM_RETRY_S
            if self._lhm_down_since is None:
                self._lhm_down_since = now
            self._watchdog(now)
            return
        self._lhm_down_since = None
        s.lhm_ok = True
        sensors = []
        _walk(data, [], sensors)
        for path, name, kind, val in sensors:
            p = "/".join(path).lower()
            n = name.lower()
            is_cpu = "cpu" in p or "ryzen" in p or "intel" in p
            is_gpu = "gpu" in p or "radeon" in p or "geforce" in p or "nvidia" in p
            if kind == "Temperature":
                if is_cpu and s.cpu_temp is None and ("tctl" in n or "package" in n or "core" in n or "cpu" in n):
                    s.cpu_temp = val
                elif is_gpu and "hot spot" in n:
                    s.gpu_hotspot = val
                elif is_gpu and "memory" in n:
                    s.gpu_memtemp = val
                elif is_gpu and s.gpu_temp is None and ("core" in n or "gpu" in n):
                    s.gpu_temp = val
            elif kind == "Load" and is_gpu and s.gpu_pct is None and n.startswith("gpu core"):
                s.gpu_pct = val
            elif kind == "SmallData" and is_gpu:
                if "memory used" in n and s.gpu_mem_used_mb is None:
                    s.gpu_mem_used_mb = val
                elif "memory total" in n and s.gpu_mem_total_mb is None:
                    s.gpu_mem_total_mb = val


def _walk(node, path, out):
    """Percorre a arvore do data.json do LHM e junta (caminho, nome, tipo, valor)."""
    text = node.get("Text", "")
    children = node.get("Children", [])
    kind = node.get("Type") or node.get("SensorType")
    if "Value" in node and not children:
        raw = str(node.get("Value", "")).replace(",", ".")
        try:
            val = float(raw.split()[0])
        except (ValueError, IndexError):
            return
        if kind is None:
            # versoes antigas do LHM nao mandam Type: deduz do grupo pai
            kind = path[-1] if path else ""
            kind = {"Temperatures": "Temperature", "Load": "Load", "Data": "SmallData"}.get(kind, kind)
        out.append((path, text, kind, val))
        return
    for c in children:
        _walk(c, path + [text], out)
