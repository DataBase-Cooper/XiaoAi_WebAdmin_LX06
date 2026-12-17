/* A-owned saved connection projection. Borrowed only for one caps request. */
#ifndef LX06_TOKEN_SYNC_PROFILE_H
#define LX06_TOKEN_SYNC_PROFILE_H
struct ts_profile {
    char host[129],ca_file[2049],token[129],spki[65];unsigned port;
    char phone_allowlist[2049],speaker_allowlist[2049];
};
#endif
