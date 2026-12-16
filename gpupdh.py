"""
Uso da GPU e VRAM pelos contadores de desempenho do Windows (PDH), sem programa extra.
E o mesmo dado que o Gerenciador de Tarefas mostra. Temperatura nao vem por aqui
(precisa do LibreHardwareMonitor).
"""
import ctypes
import ctypes.wintypes as wt
import time

PDH_FMT_DOUBLE = 0x00000200
PDH_MORE_DATA = 0x800007D2
ERROR_SUCCESS = 0

pdh = ctypes.windll.pdh


class PDH_FMT_COUNTERVALUE(ctypes.Structure):
    _fields_ = [("CStatus", wt.DWORD), ("doubleValue", ctypes.c_double)]


class PDH_FMT_COUNTERVALUE_ITEM_W(ctypes.Structure):
    _fields_ = [("szName", wt.LPWSTR), ("FmtValue", PDH_FMT_COUNTERVALUE)]


pdh.PdhOpenQueryW.argtypes = [wt.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p)]
pdh.PdhAddEnglishCounterW.argtypes = [ctypes.c_void_p, wt.LPCWSTR, ctypes.c_size_t, ctypes.POINTER(ctypes.c_void_p)]
pdh.PdhCollectQueryData.argtypes = [ctypes.c_void_p]
pdh.PdhGetFormattedCounterArrayW.argtypes = [ctypes.c_void_p, wt.DWORD, ctypes.POINTER(wt.DWORD),
                                            ctypes.POINTER(wt.DWORD), ctypes.c_void_p]
pdh.PdhCloseQuery.argtypes = [ctypes.c_void_p]
for _f in (pdh.PdhOpenQueryW, pdh.PdhAddEnglishCounterW, pdh.PdhCollectQueryData,
           pdh.PdhGetFormattedCounterArrayW, pdh.PdhCloseQuery):
    _f.restype = ctypes.c_uint32  # codigos PDH sao DWORD (0x8000xxxx); como c_int virariam negativos


class GpuCounters:
    def __init__(self):
        self.ok = False
        self.q = ctypes.c_void_p()
        self.c_util = ctypes.c_void_p()
        self.c_mem = ctypes.c_void_p()
        try:
            if pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.q)) != ERROR_SUCCESS:
                return
            # 3D engine de todos os processos somado = "GPU" do Gerenciador de Tarefas
            r1 = pdh.PdhAddEnglishCounterW(self.q, r"\GPU Engine(*)\Utilization Percentage", 0, ctypes.byref(self.c_util))
            r2 = pdh.PdhAddEnglishCounterW(self.q, r"\GPU Adapter Memory(*)\Dedicated Usage", 0, ctypes.byref(self.c_mem))
            if r1 != ERROR_SUCCESS and r2 != ERROR_SUCCESS:
                return
            pdh.PdhCollectQueryData(self.q)  # primeira coleta so inicializa as taxas
            self.ok = True
            self._last = time.time()
        except Exception:
            self.ok = False

    def _array(self, counter):
        size = wt.DWORD(0)
        count = wt.DWORD(0)
        r = pdh.PdhGetFormattedCounterArrayW(counter, PDH_FMT_DOUBLE, ctypes.byref(size), ctypes.byref(count), None)
        if r != PDH_MORE_DATA or size.value == 0:
            return []
        buf = ctypes.create_string_buffer(size.value)
        r = pdh.PdhGetFormattedCounterArrayW(counter, PDH_FMT_DOUBLE, ctypes.byref(size), ctypes.byref(count), buf)
        if r != ERROR_SUCCESS:
            return []
        items = ctypes.cast(buf, ctypes.POINTER(PDH_FMT_COUNTERVALUE_ITEM_W))
        out = []
        for i in range(count.value):
            it = items[i]
            if it.FmtValue.CStatus == 0:
                out.append((it.szName or "", it.FmtValue.doubleValue))
        return out

    def read(self):
        """Retorna (gpu_pct ou None, vram_usada_mb ou None)."""
        if not self.ok:
            return None, None
        try:
            if pdh.PdhCollectQueryData(self.q) != ERROR_SUCCESS:
                return None, None
            util = self._array(self.c_util)
            mem = self._array(self.c_mem)
            util3d = [v for n, v in util if "engtype_3D" in n]
            pct = min(100.0, sum(util3d)) if util3d else (min(100.0, sum(v for _, v in util)) if util else None)
            vram = max((v for _, v in mem), default=None)
            return pct, (vram / 2**20 if vram is not None else None)
        except Exception:
            return None, None

    def close(self):
        try:
            if self.q:
                pdh.PdhCloseQuery(self.q)
        except Exception:
            pass


if __name__ == "__main__":
    g = GpuCounters()
    print("ok:", g.ok)
    for _ in range(3):
        time.sleep(1)
        print(g.read())
