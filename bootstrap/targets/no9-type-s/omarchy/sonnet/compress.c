// SPDX-License-Identifier: GPL-2.0-only
#define ZSTD_STATIC_LINKING_ONLY
#include <zstd.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>

/* The x86 decompressor has a fixed payload slot. The zstd CLI doesn't expose
 * both block splitters, and even -22 alone overflows the slot. */
int main(void)
{
	struct stat st;
	if (fstat(0, &st) || st.st_size <= 0)
		return 1;
	void *src = mmap(NULL, st.st_size, PROT_READ, MAP_PRIVATE, 0, 0);
	size_t cap = ZSTD_compressBound(st.st_size);
	void *dst = malloc(cap);
	ZSTD_CCtx *ctx = ZSTD_createCCtx();
	if (!ctx || !dst || src == MAP_FAILED ||
	    ZSTD_isError(ZSTD_CCtx_setParameter(ctx, ZSTD_c_compressionLevel, 22)) ||
	    ZSTD_isError(ZSTD_CCtx_setParameter(ctx, ZSTD_c_checksumFlag, 1)) ||
	    ZSTD_isError(ZSTD_CCtx_setParameter(ctx, ZSTD_c_blockSplitterLevel, 6)) ||
	    ZSTD_isError(ZSTD_CCtx_setParameter(ctx, ZSTD_c_splitAfterSequences, ZSTD_ps_enable)) ||
	    ZSTD_isError(ZSTD_CCtx_setParameter(ctx, ZSTD_c_targetLength, 2048)))
		return 1;
	size_t size = ZSTD_compress2(ctx, dst, cap, src, st.st_size);
	return ZSTD_isError(size) || fwrite(dst, 1, size, stdout) != size || fclose(stdout);
}
