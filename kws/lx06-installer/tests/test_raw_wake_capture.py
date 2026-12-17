"""Exercise the ALSA interposer, session lease and credentialed PCM transport."""
import os
from pathlib import Path
import select
import struct
import subprocess
import tempfile
import time
import unittest


HOOK = Path(__file__).resolve().parents[1] / 'hooks/xiaoai'
HEADER = struct.Struct('<4s16s16sQQ')
FRAME_BYTES = HEADER.size + 640

ENGINE = '''
.text
.global AudioRecord_ReadEx
.type AudioRecord_ReadEx,@function
AudioRecord_ReadEx:
    push %rbp
    jmp capture
    .org AudioRecord_ReadEx + 0x1b3
capture:
    call snd_pcm_readi@PLT
    pop %rbp
    ret
.size AudioRecord_ReadEx, .-AudioRecord_ReadEx
.section .note.GNU-stack,"",@progbits
'''

ALSA = r'''
#include <errno.h>
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
static uint32_t app = 100000;
static uint32_t trigger = 10;
static int running = 1;
static unsigned channels = 8;
static unsigned sw_value = 123456;
static unsigned resets;
static int16_t voice;
static int switch_now;
extern void rotate_epoch(void);

void fixture_input(int16_t level, int transition) { voice = level; switch_now = transition; }
long snd_pcm_readi(void *handle, void *buffer, unsigned long count) {
    if (handle != (void *)7 || errno != 19 || count != 384 || !running || channels != 8 || sw_value != 123456) return -1;
    if (switch_now) rotate_epoch();
    int16_t *samples = buffer;
    for (unsigned long frame = 0; frame < count; ++frame) {
        int16_t value = FIXTURE_CHANNEL == 4 && frame % 48 >= 24 ? -voice : voice;
        for (int channel = 0; channel < 8; ++channel)
            samples[frame * 8 + channel] = channel == FIXTURE_CHANNEL ? value : -16000;
    }
    app += count;
    errno = 12;
    return (long)count;
}
size_t snd_pcm_status_sizeof(void) { return 108; }
int snd_pcm_status(void *handle, uint32_t *fields) {
    if (handle != (void *)7) return -1;
    memset(fields, 0, 108);
    fields[0] = running ? 3 : 2; fields[1] = trigger; fields[2] = 10;
    fields[5] = app; fields[6] = app + 128; fields[8] = 128;
    errno = 83;
    return 0;
}
int snd_pcm_type(const void *handle) { (void)handle; return 0; }
int snd_pcm_stream(const void *handle) { (void)handle; return 1; }
const char *snd_pcm_name(void *handle) { (void)handle; return "hw:0,3"; }
int snd_pcm_get_params(void *handle, unsigned long *buffer, unsigned long *period) {
    (void)handle; *buffer = 8192; *period = 512; return 0;
}
size_t snd_pcm_hw_params_sizeof(void) { return sizeof(unsigned); }
int snd_pcm_hw_params_current(void *handle, void *params) {
    (void)handle;
    *(unsigned *)params = channels | (getenv("LX06_FIXTURE_READONLY_SNAPSHOT") ? 0x100u : 0u);
    return 0;
}
int snd_pcm_hw_params_get_format(const void *params, int *out) { (void)params; *out = 2; return 0; }
int snd_pcm_hw_params_get_access(const void *params, int *out) { (void)params; *out = 3; return 0; }
int snd_pcm_hw_params_get_channels(const void *params, unsigned *out) { *out = *(const unsigned *)params & 255u; return 0; }
int snd_pcm_hw_params_get_rate(const void *params, unsigned *out, int *direction) {
    (void)params; (void)direction; *out = 48000; return 0;
}
int snd_pcm_drop(void *handle) { (void)handle; running = 0; return 0; }
int snd_pcm_hw_free(void *handle) { (void)handle; return running ? -EINVAL : 0; }
int snd_pcm_hw_params_any(void *handle, void *params) { (void)handle; *(unsigned *)params = 8; return 1; }
int snd_pcm_hw_params_set_channels(void *handle, void *params, unsigned value) { (void)handle; *(unsigned *)params = value; return 0; }
int snd_pcm_hw_params_set_access(void *handle, void *params, int access) { (void)handle; (void)params; return access == 3 ? 0 : -EINVAL; }
int snd_pcm_hw_params_set_format(void *handle, void *params, int format) { (void)handle; (void)params; return format == 2 ? 0 : -EINVAL; }
int snd_pcm_hw_params_set_rate(void *handle, void *params, unsigned rate, int dir) { (void)handle; (void)params; (void)dir; return rate == 48000 ? 0 : -EINVAL; }
int snd_pcm_hw_params_set_period_size(void *handle, void *params, unsigned long period, int dir) { (void)handle; (void)params; (void)dir; return period == 512 ? 0 : -EINVAL; }
int snd_pcm_hw_params_set_buffer_size(void *handle, void *params, unsigned long size) { (void)handle; (void)params; return size == 8192 ? 0 : -EINVAL; }
int snd_pcm_hw_params(void *handle, void *params) {
    (void)handle;
    if (*(const unsigned *)params & 0x100u) return -EINVAL;
    channels = *(unsigned *)params;
    sw_value = 0;
    if (channels == 2 && getenv("LX06_FIXTURE_REJECT_NARROW")) return -EINVAL;
    return 0;
}
int snd_pcm_prepare(void *handle) { (void)handle; if (channels == 2) ++resets; return 0; }
int snd_pcm_start(void *handle) { (void)handle; running = 1; app = 0; ++trigger; return 0; }
size_t snd_pcm_sw_params_sizeof(void) { return sizeof(unsigned); }
int snd_pcm_sw_params_current(void *handle, void *params) { (void)handle; *(unsigned *)params = sw_value; return 0; }
int snd_pcm_sw_params(void *handle, void *params) { (void)handle; sw_value = *(unsigned *)params; return 0; }
unsigned fixture_resets(void) { return resets; }
'''

DRIVER = r'''
#define _GNU_SOURCE
#include "session-epoch.h"
extern long AudioRecord_ReadEx(void *, void *, unsigned long);
extern void fixture_input(int16_t level, int transition);
extern unsigned fixture_resets(void);
void rotate_epoch(void) {
    int lease = lx06_session_take_idle();
    if (lease < 0 || lx06_idle_epoch_changed(lease) || close(lease)) _exit(11);
}
static void read_call(int16_t sample, int turn) {
    int16_t interleaved[384 * 8];
    fixture_input(sample, turn);
    errno = 19;
    if (AudioRecord_ReadEx((void *)7, interleaved, 384) != 384 || errno != 12) _exit(12);
    for (int i = 0; i < 384; ++i) {
        int value = FIXTURE_CHANNEL == 4 && i % 48 >= 24 ? -sample : sample;
        if (interleaved[8 * i + FIXTURE_CHANNEL] != value || interleaved[8 * i + 7] != -16000) _exit(13);
    }
}
int main(void) {
    if (getchar() == EOF) return 9;
    read_call(7777, 0);
    for (int i = 0; i < 4; ++i) read_call(1000, 0);
    printf("idle A %u\n", fixture_resets()); fflush(stdout);
    if (getchar() == EOF) return 9;
    read_call(7777, 1);
    read_call(8888, 0);
    for (int i = 0; i < 4; ++i) read_call(2222, 0);
    printf("idle B %u\n", fixture_resets()); fflush(stdout);
    if (getchar() == EOF) return 9;
    int lease = lx06_session_take_idle();
    if (lease < 0 || lx06_idle_epoch_changed(lease)) return 14;
    for (int i = 0; i < 6; ++i) read_call(3333, 0);
    close(lease);
    puts("busy reads unchanged"); fflush(stdout);
    return 0;
}
'''

NATIVE = r'''
#include <stdint.h>
void lx06_native_poll(void) {}
void lx06_native_audio(const void *p, unsigned n) { (void)p; (void)n; }
void lx06_native_audio_epoch(const void *p, const unsigned char source[16],
                            const unsigned char epoch[16], uint64_t first, uint64_t available) {
    (void)p; (void)source; (void)epoch; (void)first; (void)available;
}
'''


class RawWakeCapture(unittest.TestCase):
    def test_ns_retries_transient_probe_and_rejects_change_or_expiry(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td)
            exe = work / 'ns-publish'
            subprocess.run(['gcc','-O2','-ffunction-sections','-fdata-sections',
                            '-DLX06_RAW_WAKE_CAPTURE_TEST','-DLX06_WAKE_PAIRED_NS',
                            '-DLX06_RAW_WAKE_CAPTURE_HISTORY_FRAMES=16384',
                            f'-DLX06_SESSION_FILE="{work}/owner"',f'-DTAPDIR="{work}"',
                            '-I',str(HOOK),str(Path(__file__).with_name('ns_publish_owner.c')),
                            '-Wl,--wrap=flock,--gc-sections','-lpthread','-ldl','-lm','-o',str(exe)],
                           check=True)
            subprocess.run([exe], check=True, timeout=4)

    def test_stock_capture_drops_ring_backlog_and_blocks_mixed_epoch_read(self):
        self.exercise()

    def test_channel_reset_excludes_old_receiver_and_restores_stock_params(self):
        self.exercise(reset=True)

    def test_narrow_failure_restores_stock_without_wake_frames(self):
        self.exercise(reset=True, failure=True)

    def test_readonly_hw_snapshot_can_be_reconstructed_exactly(self):
        self.exercise(reset=True, readonly_snapshot=True)

    def exercise(self, reset=False, failure=False, readonly_snapshot=False):
        work = tempfile.TemporaryDirectory(prefix='lx06-raw-')
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        mic = root / 'mic'
        mic.mkdir()
        flags = [f'-I{HOOK}', f'-DLX06_SESSION_FILE="{root / "owner"}"', f'-DFIXTURE_CHANNEL={4 if reset else 0}']
        for filename, source in (('engine.S', ENGINE), ('alsa.c', ALSA), ('driver.c', DRIVER), ('native.c', NATIVE)):
            (root / filename).write_text(source)

        def cc(*args):
            subprocess.run(['gcc', *flags, *map(str, args)], check=True, cwd=root, capture_output=True)

        cc('-shared', '-fPIC', 'alsa.c', '-o', 'libfixture-alsa.so')
        cc('-shared', '-fPIC', 'engine.S', '-L.', '-lfixture-alsa', '-o', 'libfixture-engine.so')
        cc('-Wl,-export-dynamic', 'driver.c', '-L.', '-lfixture-engine', '-lfixture-alsa', '-o', 'stock')
        cc('-O2', '-fPIC', '-shared', '-Wall', '-Wextra', '-Werror', '-Wno-unused-function',
           '-DLX06_RAW_WAKE_CAPTURE_TEST', '-DLX06_RAW_WAKE_CAPTURE_HISTORY_FRAMES=256',
           *(['-DLX06_RAW_WAKE_CAPTURE_CHANNEL_RESET'] if reset else []),
           f'-DTAPDIR="{mic}"', HOOK / 'processed-mic-tap.c', 'native.c', '-ldl', '-o', 'tap.so')
        reader_source = (HOOK / 'processed-mic-read.c').read_text().replace('/tmp/lx06-mic', str(mic))
        (root / 'reader.c').write_text(reader_source)
        cc('-O2', f'-DKWS_PRODUCER_EXE="{root / "stock"}"', 'reader.c', '-o', 'reader')
        reader = subprocess.Popen([root / 'reader', '--name', 'kws', '--kws-epoch'], stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE)
        self.addCleanup(self.stop, reader)
        end = time.monotonic() + 2
        while not (mic / 'kws.ke2').exists() and reader.poll() is None and time.monotonic() < end:
            time.sleep(.01)
        self.assertTrue((mic / 'kws.ke2').exists())
        enrollment = None
        if readonly_snapshot:
            enrollment = subprocess.Popen([root / 'reader', '--name', 'enrollment', '--kws-epoch'],
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.addCleanup(self.stop, enrollment)
            end = time.monotonic() + 2
            while not (mic / 'enrollment.ke2').exists() and enrollment.poll() is None and time.monotonic() < end:
                time.sleep(.01)
            self.assertTrue((mic / 'enrollment.ke2').exists())
        environment = dict(os.environ, LD_LIBRARY_PATH=str(root), LD_PRELOAD=str(root / 'tap.so'))
        if failure:
            environment['LX06_FIXTURE_REJECT_NARROW'] = '1'
        if readonly_snapshot:
            environment['LX06_FIXTURE_READONLY_SNAPSHOT'] = '1'
        stock = subprocess.Popen([root / 'stock'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=environment)
        self.addCleanup(self.stop, stock)

        frames = []
        for index, (expected, first_read, label) in enumerate(((1000, 100000, 'A'), (2222, 102304, 'B')), 1):
            stock.stdin.write(b'\n'); stock.stdin.flush()
            self.assertTrue(select.select([stock.stdout], [], [], 2)[0])
            self.assertEqual(stock.stdout.readline(), f'idle {label} {index if reset and not failure else 0}\n'.encode())
            if failure:
                self.assertFalse(select.select([reader.stdout], [], [], .1)[0])
                continue
            self.assertTrue(select.select([reader.stdout], [], [], 2)[0])
            record = os.read(reader.stdout.fileno(), 4096)
            self.assertEqual(len(record), FRAME_BYTES)
            if enrollment:
                self.assertTrue(select.select([enrollment.stdout], [], [], 2)[0])
                self.assertEqual(os.read(enrollment.stdout.fileno(), 4096), record)
            fields = HEADER.unpack_from(record)
            magic, origin, epoch, position, available_ms = fields
            self.assertEqual(magic, b'KWE2')
            self.assertNotEqual(origin, bytes(16))
            self.assertNotEqual(epoch, bytes(16))
            minimum = (0 if reset else first_read) + 128 + 256 + 30
            self.assertEqual(position, (minimum + 2) // 3 + (32 if reset else 0))
            if reset:
                fir = (51,17,-58,-146,-134,84,426,555,114,-838,-1592,-1105,1213,4834,
                       8186,9554,8186,4834,1213,-1105,-1592,-838,114,555,426,84,-134,-146,-58,17,51)
                def decimated(n):
                    return int(sum(w * (expected if (3*n-30+i) % 48 < 24 else -expected)
                                   for i,w in enumerate(fir)) / 32768)
                result = []
                for n in range(position,position+320):
                    hp = decimated(n) - int(sum(decimated(k) for k in range(n-32,n+33)) / 65)
                    result.append(min(32767,max(-32768,8*hp)))
                self.assertEqual(record[HEADER.size:], struct.pack('<320h',*result))
            else:
                self.assertEqual(record[HEADER.size:], struct.pack('<h', expected) * 320)
            self.assertGreater(available_ms, 0)
            frames.append(fields)
        if not failure:
            self.assertNotEqual(frames[0][1], frames[1][1])
            self.assertNotEqual(frames[0][2], frames[1][2])
            self.assertGreaterEqual(frames[1][4], frames[0][4])
        stock.stdin.write(b'\n'); stock.stdin.flush()
        self.assertEqual(stock.stdout.readline(), b'busy reads unchanged\n')
        self.assertFalse(select.select([reader.stdout], [], [], .1)[0])
        self.assertEqual(stock.wait(timeout=2), 0)

    @staticmethod
    def stop(process):
        if process.poll() is None:
            process.terminate()
        process.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main()
