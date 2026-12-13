# Instagram Graph API setup (optional, free)

`find_reels` can also use Instagram's official API with your own account: hashtag search (`hashtags`) and a creator watch list (`creators`). It's free, but you have to set it up yourself on Meta's site. The tool never signs up or logs in for you.

Not tested yet: none of this has been run against a real Meta app. Field names and limits come from Meta's docs (checked 2026-12-14, Graph API v27.0); the setup steps follow Meta's usual flow and its screens may be worded differently.

## What you need to do

1. **Make your Instagram account a Creator (or Business) account.** In the Instagram app: Settings → Account type and tools → Switch to professional account → Creator. Free, and you can switch back.
2. **Link a Facebook Page to it.** Make a Page if you have none (it can stay empty), then in Instagram: Edit profile → Page → connect. The API works through that Page.
3. **Create a Meta app** at [developers.facebook.com/apps](https://developers.facebook.com/apps): type "Business", add the product **Instagram** and pick **API setup with Facebook login**. Keep the app in development mode; you are its admin.
4. **Get a token** in the [Graph API Explorer](https://developers.facebook.com/tools/explorer/): pick your app, choose "Get User Access Token" and tick `instagram_basic`, `pages_show_list`, `pages_read_engagement` and `instagram_manage_insights` (Business Discovery lists the last two). Explorer tokens last about an hour; swap it for a long-lived one (about 60 days) with the "Access Token Debugger" → "Extend Access Token".
5. **Find your Instagram user id:** in the Explorer run `me/accounts?fields=instagram_business_account` and copy the `instagram_business_account` id.
6. **Set them for your user only** (never in a file in the repo), then start a new terminal or Claude session:

```powershell
[Environment]::SetEnvironmentVariable("IG_GRAPH_TOKEN", "<token>", "User")
```

```powershell
[Environment]::SetEnvironmentVariable("IG_USER_ID", "<id>", "User")
```

`IG_GRAPH_VERSION` is optional (default `v27.0`).

## Does it need Meta's App Review?

- **Business Discovery (`creators`):** your app only serves your own account, so Standard Access should be enough. Meta's overview: "If your app only serves your Instagram professional account or an account you manage, Standard Access is all your app needs." Not tested.
- **Hashtag search (`hashtags`):** unclear. The hashtag page says you "must undergo App Review" for the **Instagram Public Content Access** feature, while Standard Access is meant for people with a role on the app. It may work for you as the app's admin, or it may need App Review (which also needs Business Verification). Not tested: try it once; if Meta refuses, the result shows Meta's message.

## Limits (from Meta's docs)

- **30 different hashtags per rolling 7 days** per Instagram account. Asking for top or recent media of a hashtag counts too. The tool keeps its own list in `%LOCALAPPDATA%\insta-search\graph-hashtags.json`, refuses a 31st and says when the oldest frees up. Hashtags searched by other apps on the same account aren't in that list.
- Hashtag results: top media and media from the **last 24 hours** only, up to 50 per page. Meta never returns the creator's username for hashtag media, so those reels show no creator. From 2027-02-16 top media is capped at 200 per hashtag.
- Business Discovery: public data of other Business or Creator accounts only (not age-gated ones). `view_count` exists only here. The tool logs which fields actually came back to `graph-fields.log` in the same folder.
- Rate limits: Meta's platform limits. On a rate-limit or token error the source stops and the result says why.

## Watch list

Make `%LOCALAPPDATA%\insta-search\creators.txt` with one username per line (`@` optional, `#` lines are skipped). Then:

```powershell
.venv\Scripts\insta-search find "scroll animation" --creators
```

```powershell
.venv\Scripts\insta-search find "scroll animation" --hashtag cssanimation
```

## What goes to Meta

Your token, your Instagram user id, the hashtags you pass and the usernames in `creators.txt`. The token travels as Meta's documented `access_token` parameter over HTTPS and is never written to a file by the tool.
