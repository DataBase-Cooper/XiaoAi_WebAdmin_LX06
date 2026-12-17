/* Only the stable SQLite 3 ABI available on RC164. No new SQLite in rootfs. */
typedef struct sqlite3 sqlite3;
typedef struct sqlite3_stmt sqlite3_stmt;
extern int sqlite3_open_v2(const char*,sqlite3**,int,const char*);
extern int sqlite3_close(sqlite3*);
extern int sqlite3_busy_timeout(sqlite3*,int);
extern int sqlite3_exec(sqlite3*, const char*,int (*)(void*,int,char**,char**),void*,char**);
extern int sqlite3_prepare_v2(sqlite3*,const char*,int,sqlite3_stmt**,const char**);
extern int sqlite3_finalize(sqlite3_stmt*);
extern int sqlite3_step(sqlite3_stmt*);
extern int sqlite3_reset(sqlite3_stmt*);
extern int sqlite3_bind_text(sqlite3_stmt*,int,const char*,int,void (*)(void*));
extern int sqlite3_bind_int(sqlite3_stmt*,int,int);
extern int sqlite3_column_int(sqlite3_stmt*,int);
extern const unsigned char* sqlite3_column_text(sqlite3_stmt*,int);
extern int sqlite3_changes(sqlite3*);
extern long long sqlite3_last_insert_rowid(sqlite3*);
#define ROW 100
#define DONE 101
#define TRANSIENT ((void (*)(void*))-1)
