#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <arpa/inet.h> /* For htonl (host to network long) */

typedef uint32_t __be32;
typedef uint32_t u32;

struct xdr_stream {
    __be32 *p;
    __be32 *end;
};

static __be32 *xdr_reserve_space(struct xdr_stream *xdr, size_t nbytes)
{
    __be32 *p = xdr->p;
    /* Round up to the next 4-byte boundary */
    size_t nwords = (nbytes + 3) >> 2; 

    if (p + nwords > xdr->end)
        return NULL;

    xdr->p += nwords;
    return p;
}

/* Student implementation inserted here */
__STUDENT_CODE__

int main(void) {
    int passed = 0, total = 5;
    
    uint32_t buffer[256]; 
    struct xdr_stream xdr;

    printf("Test 1: [xdr_encode_u32] Basic Integer Encoding... ");
    {
        /* Setup */
        memset(buffer, 0, sizeof(buffer));
        xdr.p = buffer;
        xdr.end = buffer + 256;
        u32 test_val = 0xDEADBEEF;

        /* Call student function */
        int ret = xdr_encode_u32(&xdr, test_val);

        /* Verify result: Return 0, stream advanced 1 word, value is Big Endian */
        if (ret == 0 && 
            xdr.p == buffer + 1 && 
            buffer[0] == htonl(test_val)) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL (Ret: %d, Val: 0x%08x, Expected: 0x%08x)\n", 
                   ret, buffer[0], htonl(test_val));
        }
    }

    printf("Test 2: [xdr_encode_u32] Buffer Overflow Protection... ");
    {
        /* Setup */
        xdr.p = buffer;
        xdr.end = buffer; // End == Start means 0 capacity

        /* Call student function */
        int ret = xdr_encode_u32(&xdr, 100);

        /* Verify result: Should fail gracefully */
        if (ret == -1) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL (Expected -1, got %d)\n", ret);
        }
    }

    printf("Test 3: [xdr_encode_opaque] Aligned Data (No Padding)... ");
    {
        /* Setup */
        memset(buffer, 0, sizeof(buffer));
        xdr.p = buffer;
        xdr.end = buffer + 256;
        char *data = "DATA"; // 4 bytes
        
        /* Call student function */
        int ret = xdr_encode_opaque(&xdr, data, 4);

        /* Verify: 
           Word 0: Length (4) 
           Word 1: "DATA" (0x44415441) 
        */
        if (ret == 0 && 
            buffer[0] == htonl(4) && 
            memcmp(&buffer[1], "DATA", 4) == 0) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL\n");
        }
    }

    printf("Test 4: [xdr_encode_opaque] Unaligned Data (Requires Padding)... ");
    {
        /* Setup */
        memset(buffer, 0xFF, sizeof(buffer)); // Fill with garbage to ensure padding is zeroed
        xdr.p = buffer;
        xdr.end = buffer + 256;
        char *data = "HELLO"; // 5 bytes
        
        /* Call student function */
        int ret = xdr_encode_opaque(&xdr, data, 5);

        /* Verify:
           Total size: 4 bytes (len) + 5 bytes (data) + 3 bytes (pad) = 12 bytes (3 words)
           Word 0: Length (5)
           Word 1: "HELL"
           Word 2: 'O' followed by 3 zero bytes
        */
        uint8_t padded_check[4] = {'O', 0, 0, 0};
        
        if (ret == 0 &&
            buffer[0] == htonl(5) &&
            memcmp(&buffer[1], "HELL", 4) == 0 &&
            memcmp(&buffer[2], padded_check, 4) == 0) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL (Padding byte check failed)\n");
        }
    }

    printf("Test 5: [xdr_encode_opaque] Opaque Buffer Overflow... ");
    {
        /* Setup */
        xdr.p = buffer;
        xdr.end = buffer + 1; // Only space for 1 word (4 bytes)
        char *data = "TEST";
        
        /* Call student function */
        int ret = xdr_encode_opaque(&xdr, data, 4);

        /* Verify result */
        if (ret == -1) {
            printf("PASS\n"); passed++;
        } else {
            printf("FAIL (Expected -1, got %d)\n", ret);
        }
    }

    printf("\nScore: %d/%d\n", passed, total);
    return 0;
}