#include "kte.h"
#include <stdio.h>
int main(void) {
#ifdef USE_KTE
  const uint8_t text[] = "Aក្រB";
  for (uint32_t model=0;model<4;model++) {
    printf("%u: %zu %zu %zu\n",model,kte_next_boundary(text,11,1),kte_str_width(text,10,model),kte_str_width(text,11,model));
  }
#else
  puts("baseline");
#endif
}
