# Platforms

Limits change often. Last checked: 14 December 2026. If that is more than about three months ago, check the sources again, then update `scripts/platforms.json` (including `checked`) and this page. The scripts read their numbers from that file.

## Which version goes where

| Platform | Landscape 16:9 | Portrait 9:16 |
|---|---|---|
| YouTube | Normal video | Shorts, up to 3 minutes |
| Instagram | Possible, but small on the screen | Reels, the usual choice |
| Facebook | Possible, also becomes a reel | Reels |
| LinkedIn | Good for desktop readers | Good for phone readers |
| TikTok | Possible, but small on the screen | The usual choice |

## Limits

"Official" means read on the platform's own page. "Reported" means quoted by other sites from a page that could not be opened directly.

| Platform | Length | File size | Basis |
|---|---|---|---|
| YouTube | 12 hours. 15 minutes without a verified account. | 256 GB | Official [1] |
| YouTube Shorts | Square or portrait up to 3 minutes. Longer portrait videos are normal videos. | as above | Official [2] |
| Instagram Reels | 20 minutes. Over 3 minutes they are not recommended to new viewers. | No published limit in the app | Reported from [3] |
| Instagram through posting tools | 3 seconds to 15 minutes | 300 MB | Official [4] |
| Facebook Reels | "will also not have any length or format restrictions" | No published limit | Official [5] |
| LinkedIn, personal profile | 3 seconds to 15 minutes | 75 KB to 5 GB | Official [6] |
| LinkedIn, company page | 3 seconds to 10 minutes | 75 KB to 5 GB | Official [7] |
| TikTok | 60 minutes as an upload. Some accounts get less. | No published limit in the app | Reported from TikTok Support |
| TikTok through posting tools | 3, 5 or 10 minutes depending on the account | 4 GB | Official [8] |

Both versions (H.264, AAC, MP4, 30 frames per second) fit the published format rules of all five.

## Safe area in portrait

Apps place the account name, caption and buttons over the picture. The shares below are the area to keep free of text and logos.

| Platform | Top | Bottom | Left | Right | Basis |
|---|---|---|---|---|---|
| Instagram and Facebook Reels | 14 % | 35 % | 6 % | 6 % | Official, for ads [9] |
| TikTok | 12.5 % | 34.5 % | 11 % | 11 %, more beside the buttons | Measured by third parties from the ad template |
| YouTube Shorts | 15 % | 35 % | 4.5 % | 18 % | Measured by third parties from the ad template |
| LinkedIn | – | – | – | – | Nothing published |

`SAFE` in `scenes.js` combines the strictest values of the chosen platforms. With all five it is about 770 x 960 pixels in the upper middle of the 1080 x 1920 picture. These are advertising rules, so they are on the cautious side for normal posts. Pictures may go beyond the area, text should not.

## Things that surprise people

- **Music in Shorts:** A Short longer than one minute with an active copyright claim is blocked worldwide [2]. Generated music (`pad`, `clave`) avoids this. With the user's own music file, point it out.
- **AI label:** TikTok requires a label for realistic AI-generated sound, pictures and video. YouTube asks about AI use when uploading and requires it for realistic synthetic scenes or people. Whether a plain synthetic narrator needs it there is not clearly stated. The rules of Meta and LinkedIn were not checked. Recommend switching the label on. It does no harm, and the closing titles already say it.
- **Muted viewing:** Many people watch without sound. Offer `subtitles.srt` for upload on platforms that accept it.

## Sources

1. https://support.google.com/youtube/answer/71673
2. https://support.google.com/youtube/answer/15424877
3. https://help.instagram.com/2720958398006062 (quoted at https://captain-hook.ai/video-specs/instagram-reels)
4. https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media
5. https://about.fb.com/news/2025/06/making-it-easier-create-videos-facebook/
6. https://www.linkedin.com/help/linkedin/answer/a548372
7. https://www.linkedin.com/help/linkedin/answer/a1311816
8. https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide
9. https://www.facebook.com/business/ads-guide/update/video/instagram-reels

Further: YouTube on AI disclosure https://support.google.com/youtube/answer/14328491, TikTok and Shorts margins https://www.toolswebpro.com/guides/tiktok-reels-shorts-safe-zones-2026, TikTok length https://deepege.com/en/guides/tiktok-video-length/
