/* New native consumers of the unchanged original source/TLS constructor. */
#include "t283_accepted_profile_fixture.c"
#include <sys/wait.h>
int st_fork_current(t15_fixture *f){
 int pair[2];if(pipe2(pair,O_CLOEXEC))return -9;pid_t child=fork();if(child<0)return -9;
 if(!child){close(pair[0]);int result=selected_script_current(f->source.selected);int ok=write(pair[1],&result,sizeof result)==sizeof result;_exit(ok?0:1);}
 close(pair[1]);int result=-9,status=-1;ssize_t n=read(pair[0],&result,sizeof result);close(pair[0]);if(waitpid(child,&status,0)!=child||n!=sizeof result||!WIFEXITED(status)||WEXITSTATUS(status))return -9;return result;
}
#ifdef LX06_SELECTED_SOURCE_TOKEN_H
void *st_token(t15_fixture *f,uint64_t run,uint64_t epoch){return br_profile_owner_source_token(f->owner,run,epoch,f);}
int64_t st_inspect(t15_fixture *f,struct selected_source_token *token,int key,int wrong){
 struct selected_source_state s;int rc=selected_source_token_inspect(token,wrong?(const void *)&f->resource:(const void *)f,&s);if(rc!=1)return rc;
 switch(key){case 0:return s.dispatch_current;case 1:return s.retired;case 2:return s.original_hold;
 case 3:return s.source_descriptors;case 4:return s.ca_descriptor;case 5:return (int64_t)s.source_incarnation;
 case 6:return (int64_t)s.capture_incarnation;case 7:return (int64_t)s.token_incarnation;case 8:return (int64_t)s.run;
 case 9:return (int64_t)s.epoch;case 10:return s.issuer_pid;case 11:return (int64_t)s.revision;}return -9;
}
int st_token_free(t15_fixture *f,struct selected_source_token *token,int wrong){return selected_source_token_free(token,wrong?(const void *)&f->resource:(const void *)f);}
int st_fork_token(t15_fixture *f,struct selected_source_token *token){
 int pair[2];if(pipe2(pair,O_CLOEXEC))return -9;pid_t child=fork();if(child<0)return -9;
 if(!child){close(pair[0]);struct selected_source_state s;int rc=selected_source_token_inspect(token,f,&s);int dropped=selected_source_token_free(token,f);int result=rc==-1&&dropped==-1;int ok=write(pair[1],&result,sizeof result)==sizeof result;_exit(ok?0:1);}
 close(pair[1]);int result=-9,status=-1;ssize_t n=read(pair[0],&result,sizeof result);close(pair[0]);if(waitpid(child,&status,0)!=child||n!=sizeof result||!WIFEXITED(status)||WEXITSTATUS(status))return -9;return result;
}
int st_source_fd(t15_fixture *f,int index){return index<3?f->source.file[index]:index<6?f->source.directory[index-3]:index<9?f->source.parent[index-6]:index==9?f->source.lock:f->source.selected?f->source.selected->ca:-1;}
int st_reload(t15_fixture *f,const char *root,uint64_t revision){
 int parent=open(root,O_RDONLY|O_DIRECTORY|O_CLOEXEC),d[3]={-1,-1,-1};
 const char *entries[]={"scripts","settings","flows"},*names[]={"fixture.sh","fixture.sh.json","bridge_flows.json"};
 for(unsigned i=0;i<3;i++)d[i]=openat(parent,entries[i],O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW);
 int parents[]={parent,parent,parent};int rc=eo_saved_load(&f->source,f->objects,d,parents,entries,names,revision,digest,nfc,NULL);
 for(unsigned i=0;i<3;i++)if(d[i]>=0)close(d[i]);if(parent>=0)close(parent);return rc;
}
int st_exhaust_incarnations(void){selected_source_serial=UINT64_MAX;return 0;}
#endif
