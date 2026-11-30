#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <math.h>
#include <sched.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

enum { BLOCKS=48, FIXED=8, CAP=1024 };
typedef struct { uint64_t elapsed; int blocks, async; } Sample;
typedef struct {
    uint64_t foreground, recovery, active, start, probe, compute;
    int done, guard, kills, count, lost[3];
    Sample samples[CAP];
} Metrics;

static Metrics *m;
static size_t bytes;
static int adaptive, calendar, fault, dirfd;
static const int kills[][4]={{0},{32,0},{11,25,38,0},{20,43,0}};
static const uint64_t mtbf=120000000, budget=5000000000ULL;
static void die(const char *s){perror(s);_exit(2);}
static uint64_t ns(void){
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)) die("clock");
    return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static void pin(int cpu){
    cpu_set_t set; CPU_ZERO(&set); CPU_SET(cpu,&set);
    if(sched_setaffinity(0,sizeof(set),&set)) die("affinity");
}
static void fill(unsigned char *out, int block){
    uint32_t x=0x9e3779b9u ^ (uint32_t)block;
    /* Fixed useful CPU work plus deterministic, incompressible payload. */
    for(int i=0;i<350000;i++) x=x*1664525u+1013904223u;
    for(size_t i=0;i<bytes;i+=4){
        x^=x<<13; x^=x>>17; x^=x<<5; memcpy(out+i,&x,4);
    }
}
static void transfer(int fd, unsigned char *buf, size_t size, int writing){
    while(size){
        ssize_t n=writing?write(fd,buf,size):read(fd,buf,size);
        if(n<0 && errno==EINTR) continue;
        if(n<=0) die("transfer");
        size-=(size_t)n; buf+=n;
    }
}
static void name(char *out,int first){snprintf(out,32,"part-%02d",first);}
static void persist(int first,int count,unsigned char *buf,int background){
    uint64_t t=ns();
    int fd=open("pending",O_CREAT|O_WRONLY|O_TRUNC,0600);
    if(fd<0) die("open pending");
    transfer(fd,buf,count*bytes,1);
    if(fsync(fd)||close(fd)) die("file sync");
    char dest[32]; name(dest,first);
    if(rename("pending",dest)||fsync(dirfd)) die("commit");
    int i=m->count;
    if(i>=CAP){errno=EOVERFLOW;die("metrics");}
    m->samples[i]=(Sample){ns()-t,count,background};
    m->count=i+1;
}
static int recover(int verify){
    unsigned char *buf=malloc(bytes),*expected=malloc(bytes);
    if(!buf||!expected) die("recovery allocation");
    int first=0;
    while(first<BLOCKS){
        char dest[32]; name(dest,first);
        int fd=open(dest,O_RDONLY);
        if(fd<0){if(errno==ENOENT)break;die("open part");}
        struct stat st;
        if(fstat(fd,&st)||st.st_size<=0 || st.st_size%(off_t)bytes ||
           st.st_size/(off_t)bytes>BLOCKS-first){errno=EINVAL;die("invalid segment");}
        int count=(int)(st.st_size/(off_t)bytes);
        for(int k=0;k<count;k++){
            transfer(fd,buf,bytes,0);
            if(verify){
                fill(expected,first+k);
                if(memcmp(buf,expected,bytes)){errno=EINVAL;die("integrity");}
            }
        }
        if(close(fd)) die("close part");
        first+=count;
    }
    free(buf);free(expected);return first;
}
static int cmp(const void *a,const void *b){
    uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return (x>y)-(x<y);
}
static void limits(uint64_t *interval,uint64_t *p99){
    uint64_t v[100]; int n=m->count, take=n<100?n:100;
    for(int i=0;i<take;i++)v[i]=m->samples[n-take+i].elapsed;
    if(!take)v[take++]=m->probe;
    qsort(v,take,sizeof(*v),cmp);
    double median=((double)v[(take-1)/2]+v[take/2])/2;
    *interval=(uint64_t)sqrt(2.0*median*mtbf);
    *p99=v[(99*take+99)/100-1];
}
static int collect(pid_t child,int flags){
    int status;
    pid_t p=waitpid(child,&status,flags);
    if(!p)return 0;
    if(p<0||!WIFEXITED(status)||WEXITSTATUS(status))die("writer");
    return 1;
}
static void worker(void){
    pin(0);
    uint64_t t=ns();
    int first=recover(0);
    m->recovery+=ns()-t;
    if(fault) m->lost[fault-1]=kills[calendar][fault-1]-first;
    unsigned char *buf=malloc(BLOCKS*bytes);
    if(!buf)die("worker allocation");
    /* buf is reused from offset zero after fork so subsequent stores exercise CoW. */
    pid_t child=0;
    uint64_t last=ns();
    for(int end=first+1;end<=BLOCKS;end++){
        t=ns();
        fill(buf+(end-first-1)*bytes,end-1);
        m->compute+=ns()-t;
        m->done++;
        if(kills[calendar][fault]==end)raise(SIGSTOP);
        if(end==BLOCKS)break;
        if(child && collect(child,WNOHANG))child=0;
        if(child)continue;
        uint64_t interval=0,p99=0;
        if(adaptive){
            limits(&interval,&p99);
            uint64_t stamp=ns();
            if(stamp-last<interval)continue;
            if(stamp+p99>=m->start+budget){m->guard++;continue;}
        }else if(end-first<FIXED)continue;
        m->active=ns();
        if(adaptive){
            child=fork();
            if(child<0)die("writer fork");
            if(!child){pin(1);persist(first,end-first,buf,1);_exit(0);}
        }else persist(first,end-first,buf,0);
        first=end;
        last=ns();
        m->foreground+=last-m->active;
        m->active=0;
    }
    t=ns();
    if(child)collect(child,0);
    if(first<BLOCKS)persist(first,BLOCKS-first,buf,0);
    m->foreground+=ns()-t;
    free(buf);
}
int main(int argc,char **argv){
    if(argc!=5){fprintf(stderr,"bench fixed_sync|adaptive_young_cow calendar bytes directory\n");return 2;}
    adaptive=!strcmp(argv[1],"adaptive_young_cow");
    if(!adaptive&&strcmp(argv[1],"fixed_sync"))return 2;
    calendar=atoi(argv[2]);bytes=(size_t)atol(argv[3]);
    if(calendar<0||calendar>3||(bytes!=4096&&bytes!=65536&&bytes!=262144&&bytes!=1048576))return 2;
    if(chdir(argv[4]) || prctl(PR_SET_CHILD_SUBREAPER,1))die("setup");
    dirfd=open(".",O_DIRECTORY|O_RDONLY);if(dirfd<0)die("directory");
    m=mmap(NULL,sizeof(*m),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);
    if(m==MAP_FAILED)die("shared metrics");
    /* Same calibration write and input state for both arms; excluded from wall time. */
    unsigned char *probe=calloc(1,bytes);if(!probe)die("probe");
    persist(0,1,probe,0);free(probe);m->probe=m->samples[0].elapsed;m->count=0;
    if(unlink("part-00")||fsync(dirfd))die("reset");
    m->start=ns();
    for(;;){
        pid_t pid=fork();if(pid<0)die("worker fork");
        if(!pid){if(setpgid(0,0))die("group");worker();_exit(0);}
        int status;
        if(waitpid(pid,&status,WUNTRACED)<0)die("wait");
        if(WIFEXITED(status)&&WEXITSTATUS(status)==0)break;
        if(!WIFSTOPPED(status)||WSTOPSIG(status)!=SIGSTOP)die("unexpected worker exit");
        if(kill(-pid,SIGKILL))die("kill group");
        while(waitpid(-1,&status,0)>0){}
        if(errno!=ECHILD)die("reap");
        fault++;m->kills++;
    }
    uint64_t wall=ns()-m->start;
    if(recover(1)!=BLOCKS || kills[calendar][fault])die("incomplete");
    printf("{\"wall_ns\":%"PRIu64",\"fg_ns\":%"PRIu64",\"recover_ns\":%"PRIu64",\"compute_ns\":%"PRIu64
           ",\"probe_ns\":%"PRIu64",\"validated\":%d,\"computed\":%d,\"guard_skips\":%d,\"lost\":[",
           wall,m->foreground,m->recovery,m->compute,m->probe,BLOCKS,m->done,m->guard);
    for(int i=0;i<fault;i++)printf("%s%d",i?",":"",m->lost[i]);
    printf("],\"commits\":[");
    for(int i=0;i<m->count;i++){
        Sample s=m->samples[i];printf("%s[%d,%"PRIu64",%d]",i?",":"",s.blocks,s.elapsed,s.async);
    }
    puts("]}");return 0;
}
