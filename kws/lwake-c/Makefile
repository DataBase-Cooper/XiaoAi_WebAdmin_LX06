# lwake-c — local-wake embedding engine, pure C.
# Host verification: make test   (needs python3+onnx for the tables & ref)

CC      ?= cc
CFLAGS  ?= -O3 -std=c11 -Wall -Wextra
HOSTDEF = -DLWAKE_MAX_S=144000
WAV     = /mnt/c/Users/developer/lx04-reverse/kws/wuw_test.wav

SRCS = src/lwake.c src/lwake_mel.c src/lwake_cnn.c src/lwake_tables.c

all: test_host

src/lwake_tables.c: tools/gen_tables.py weights/speech-embedding.onnx
	python3 $<

ref/wuw_full.emb.bin ref/wuw_2s.emb.bin: weights/speech-embedding.onnx tools/gen_ref.py
	python3 tools/gen_ref.py

test_host: tools/test_c.c $(SRCS)
	$(CC) $(CFLAGS) $(HOSTDEF) -Isrc $^ -lm -o $@

test: test_host ref/wuw_full.emb.bin
	./test_host $(WAV) ref/wuw_full.emb.bin ref/wuw_full.t
	./test_host $(WAV) ref/wuw_2s.emb.bin ref/wuw_2s.t 32000

clean:
	rm -f test_host src/lwake_tables.c

.PHONY: all test clean

# z10: INT8 构建 (逐通道对称 int8 权重表, ~4x 权重体积缩减)
test_host_int8: tools/test_c.c src/lwake.c src/lwake_mel.c src/lwake_cnn_int8.c src/lwake_tables_int8.c
	$(CC) $(CFLAGS) $(HOSTDEF) -Isrc $^ -lm -o $@

test_int8: test_host_int8 ref/wuw_full_int8.emb.bin
	./test_host_int8 $(WAV) ref/wuw_full_int8.emb.bin ref/wuw_full_int8.t
	./test_host_int8 $(WAV) ref/wuw_2s_int8.emb.bin ref/wuw_2s_int8.t 32000
