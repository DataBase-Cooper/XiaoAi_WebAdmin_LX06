/* Shared by both catalog parsers. Do not classify the backing track as speech. */
#ifndef LX06_STORY_MEDIA_H
#define LX06_STORY_MEDIA_H
#include <strings.h>
static int media_contains(const char *s, const char *const words[]) {
    for (int i = 0; words[i]; ++i)
        if (strstr(s, words[i])) return 1;
    return 0;
}
static int media_song(const char *s) {
    static const char *const markers[] = {
        "儿歌","歌曲","原唱","翻唱","合唱","独唱","演唱","伴唱","主唱","唱歌","歌手",
        "音乐","歌单","童谣","摇篮曲","主题曲","插曲","片头曲","片尾曲","舞曲","点歌",
        "歌词","弹唱","纯享","歌谣","金曲","歌声","伴奏","作曲","作词","单曲","新歌",
        "原声带","串烧","钢琴曲","神曲","翻弹","乐队","唱片","歌名","儿唱",NULL};
    if (media_contains(s, markers)) return 1;
    for (; *s; ++s)
        if (!strncasecmp(s,"mv",2) || !strncasecmp(s,"lyrics",6) ||
            !strncasecmp(s,"cover",5) || !strncasecmp(s,"remix",5)) return 1;
    return 0;
}
static int media_narration(const char *s) {
    static const char *const markers[] = {
        "讲故事","讲个故事","儿童故事","睡前故事","童话故事","绘本","寓言故事","成语故事",
        "有声书","有声读物","故事会","讲童话","哄睡故事","晚安故事","故事大全","动画片",
        "故事时间","故事屋","民间故事","故事大王","广播剧","有声故事",NULL};
    return media_contains(s, markers);
}
static int media_episode(const char *s) {
    const char *digits="零〇一二两三四五六七八九十百";
    int number=0;
    while (*s) {
        if (*s>='0' && *s<='9') {number=1; ++s; continue;}
        if (*s==' ') {++s;continue;}
        if (number && (!strncmp(s,"集",3) || !strncmp(s,"期",3) || !strncmp(s,"话",3) ||
            !strncmp(s,"章",3) || !strncmp(s,"回",3) || !strncmp(s,"篇",3) || !strncmp(s,"部",3))) return 1;
        number=0;
        if ((unsigned char)*s >= 0xe0) {
            for (const char *d=digits; *d; d+=3)
                if (!strncmp(s,d,3)) {number=1;break;}
        }
        s+=number ? 3 : 1;
    }
    return 0;
}
static int media_not_music(const char *s) {
    if (media_narration(s)) return 1;
    return !media_song(s) && (media_episode(s) || strstr(s,"小猪佩奇") ||
        strstr(s,"讲童话") || strstr(s,"凯叔讲") || strstr(s,"米小圈"));
}
static int media_story(const char *s) {
    return !media_song(s) && (media_narration(s) || media_episode(s) ||
        strstr(s,"故事") || strstr(s,"童话《") || strstr(s,"寓言") || strstr(s,"小猪佩奇") ||
        strstr(s,"凯叔讲") || strstr(s,"米小圈") || strstr(s,"讲给孩子"));
}
/* Preserve the series and episode outside book-title brackets. */
static void media_episode_title(char *out, size_t cap, const char *s) {
    size_t n = strcspn(s, "#\t\r\n");
    if (!n || n>=cap) return;
    memcpy(out,s,n);
    while(n && out[n-1]==' ') --n;
    out[n]=0;
}
#endif
