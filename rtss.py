"""
Le o FPS do jogo em primeiro plano pela memoria compartilhada do RivaTuner Statistics
Server (RTSS, vem com o MSI Afterburner). Se o RTSS nao estiver rodando, retorna None.

Formato (RTSSSharedMemory.h, "RTSSSharedMemoryV2"):
  header: dwSignature('RTSS'), dwVersion, dwAppEntrySize, dwAppArrOffset, dwAppArrSize,
          dwOSDEntrySize, dwOSDArrOffset, dwOSDArrSize, dwOSDFrame
  app entry: dwProcessID, szName[260], dwFlags, dwTime0, dwTime1, dwFrames, dwFrameTime, ...
  fps = dwFrames * 1000 / (dwTime1 - dwTime0)
"""
import mmap
import struct
import time

_TAG = "RTSSSharedMemoryV2"
_SIG = 0x52545353  # 'RTSS'
_HDR = struct.Struct("<9I")
_ENTRY = struct.Struct("<I260sIIIII")  # pid, name, flags, time0, time1, frames, frametime

_fail_until = 0.0


def read_fps():
    """Retorna (fps, nome_do_app) ou (None, None)."""
    global _fail_until
    if time.time() < _fail_until:
        return None, None
    try:
        mm = mmap.mmap(-1, 4096, tagname=_TAG, access=mmap.ACCESS_READ)
    except OSError:
        _fail_until = time.time() + 10
        return None, None
    try:
        sig, ver, esize, aoff, asize = _HDR.unpack_from(mm, 0)[:5]
        if sig != _SIG or esize < _ENTRY.size or asize == 0:
            return None, None
        need = aoff + asize * esize
        if need > 4096:
            mm.close()
            mm = mmap.mmap(-1, need, tagname=_TAG, access=mmap.ACCESS_READ)
        best = None
        for i in range(asize):
            pid, name, flags, t0, t1, frames, ft = _ENTRY.unpack_from(mm, aoff + i * esize)
            if pid == 0 or t1 <= t0:
                continue
            fps = frames * 1000.0 / (t1 - t0)
            app = name.split(b"\0", 1)[0].decode("latin-1")
            app = app.rsplit("\\", 1)[-1]
            if best is None or t1 > best[2]:
                best = (fps, app, t1)
        if best:
            return best[0], best[1]
        return None, None
    except (struct.error, ValueError, OSError):
        return None, None
    finally:
        try:
            mm.close()
        except Exception:
            pass


if __name__ == "__main__":
    print(read_fps())
