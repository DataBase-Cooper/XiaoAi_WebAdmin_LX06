/* Test-only direct C allocation trace. No product allocator or budget bypass. */
#include <malloc.h>
static struct { void *pointer;size_t requested,usable; } allocations[256];
static int allocation_meter,allocation_phase;
static size_t heap_live,heap_usable,heap_peak,heap_peak_usable,heap_blocks,heap_peak_blocks;
static size_t phase_start,phase_start_usable,phase_peak,phase_peak_usable,phase_blocks;
static struct { size_t bytes,count; } phase_histogram[16];
void *__real_malloc(size_t);
void *__real_calloc(size_t,size_t);
void *__real_realloc(void *,size_t);
void __real_free(void *);
static void allocation_add(void *pointer,size_t requested){
    if(!pointer||!allocation_meter)return;
    size_t usable=malloc_usable_size(pointer);unsigned i;
    for(i=0;i<256&&allocations[i].pointer;i++);assert(i<256);
    allocations[i].pointer=pointer;allocations[i].requested=requested;allocations[i].usable=usable;
    heap_live+=requested;heap_usable+=usable;heap_blocks++;
    if(heap_live>heap_peak)heap_peak=heap_live;if(heap_usable>heap_peak_usable)heap_peak_usable=heap_usable;
    if(heap_blocks>heap_peak_blocks)heap_peak_blocks=heap_blocks;
    if(allocation_phase){
        if(heap_live>phase_peak)phase_peak=heap_live;if(heap_usable>phase_peak_usable)phase_peak_usable=heap_usable;
        if(heap_blocks>phase_blocks)phase_blocks=heap_blocks;
        for(i=0;i<16&&phase_histogram[i].count&&phase_histogram[i].bytes!=requested;i++);assert(i<16);
        phase_histogram[i].bytes=requested;phase_histogram[i].count++;
    }
}
static void allocation_remove(void *pointer){
    if(!pointer)return;
    for(unsigned i=0;i<256;i++)if(allocations[i].pointer==pointer){
        heap_live-=allocations[i].requested;heap_usable-=allocations[i].usable;heap_blocks--;
        memset(allocations+i,0,sizeof allocations[i]);return;
    }
}
void *__wrap_malloc(size_t size){void *pointer=__real_malloc(size);allocation_add(pointer,size);return pointer;}
void *__wrap_calloc(size_t count,size_t size){
    void *pointer=__real_calloc(count,size);if(size&&count<=SIZE_MAX/size)allocation_add(pointer,count*size);return pointer;
}
void *__wrap_realloc(void *previous,size_t size){
    void *pointer=__real_realloc(previous,size);
    if(pointer||!size){allocation_remove(previous);allocation_add(pointer,size);}return pointer;
}
void __wrap_free(void *pointer){allocation_remove(pointer);__real_free(pointer);}
static void allocation_begin_phase(void){
    phase_start=phase_peak=heap_live;phase_start_usable=phase_peak_usable=heap_usable;
    phase_blocks=heap_blocks;memset(phase_histogram,0,sizeof phase_histogram);allocation_phase=1;
}
static void allocation_end_phase(void){allocation_phase=0;}
