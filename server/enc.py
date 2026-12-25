"""🎞️ 5.9 The door to ffmpeg for the steps that draw a video picture by picture.

With a sound a little shorter than the pictures, ffmpeg (-shortest) closes the door as soon as the sound is over. The next picture then
stopped the whole work in its last moment (BrokenPipeError), and the older engine took over without a word. Here the pictures that come
after the end are simply not needed; and when ffmpeg stops for a real reason, that reason is said."""
import subprocess
import tempfile

import media


class Encoder:
    def __init__(self, cmd):
        self.err = tempfile.TemporaryFile()
        self.p, self.shut = subprocess.Popen(media.cmd(cmd), stdin=subprocess.PIPE, stderr=self.err), False

    def write(self, b):
        if self.shut:
            return
        try:
            self.p.stdin.write(b)
        except (BrokenPipeError, ConnectionResetError):
            self.close()

    def close(self):
        """The last picture went in: waits for the file. Raises with ffmpeg's own words when it failed."""
        if self.shut:
            return
        self.shut = True
        try:
            self.p.stdin.close()
        except (BrokenPipeError, ConnectionResetError):
            pass
        try:
            rc = self.p.wait(timeout=media.TIME)
        except subprocess.TimeoutExpired:
            self.p.kill()
            rc = self.p.wait()
        if rc:
            n = self.err.seek(0, 2)
            self.err.seek(max(0, n - 1500))
            raise RuntimeError("ffmpeg stopped: " + (" / ".join(self.err.read().decode("utf-8", "replace").split("\n")[-6:]).strip(" /") or f"code {rc}")[-500:])
