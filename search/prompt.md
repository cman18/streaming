> **CHANNEL FILE:** Find feeds for exactly the networks listed in the channel
> selection file — default `search/channels/channel01.md`. Name a different
> file in the prompt to override.

> **BUDGET:** 15 minutes (override per run: `./search/run.sh <channel> <minutes>`). After every batch of
> searches, check whether the budget is spent; if it is, or fewer than
> 3 minutes remain, stop searching and deliver. HARD STOP: 20 web fetches
> max — deliver with the fallback count note, no new fetches after.

> **TASK:** Act as a specialized IPTV aggregator. Search the web for M3U8
> feeds for the channel file's networks: US, UK and CA regional feeds first;
> include international only where US feeds lack equivalent coverage. Cover
> HD, SD, regional, language and sport-specific variants. Keep candidates
> regardless of playback status; use a published direct stream URL or
> manifest where available and `Unknown` otherwise.

> **SOURCE LEDGER:** Read `search/searched-sources.md` first. Skip a page only if
> it was checked in the last 7 days. The ledger lists pages, not whole sites:
> other pages, files and newer commits on a listed site are open, and
> "Exhausted" describes that page on that date. Append every new source
> consulted to that file directly, before finishing — do not just print the rows.

> **FINDING SOURCES:** You are not limited to any site; follow leads wherever
> they go. Useful places include recently updated GitHub repositories and gists,
> forums and Reddit, free ad-supported streaming services, network and affiliate
> pages, and non-English searches. Do not report that nothing was found until you
> have tried at least 15 different searches or the budget is spent.

> **REPOSITORIES TO SCRAPE:** Check these first, then search beyond them.
> From them, take only free-to-air, free ad-supported or official broadcaster
> streams, not restreams of paid cable channels.
> - https://github.com/Free-TV/IPTV
> - https://github.com/iptv-org/iptv
> Also search other code hosts, with the same limit: GitLab (gitlab.com),
> Codeberg (codeberg.org), Bitbucket (bitbucket.org), SourceForge
> (sourceforge.net), Gitee (gitee.com) and GitFlic (gitflic.ru).

> **MANDATORY M3U STRUCTURE:** #EXTINF:-1 tvg-id="[Verified XMLTV ID or
> original source ID]" tvg-logo="[Logo_URL]" group-title="[Group]"
> tvg-chno="[No]" channel-number="[No]",[Channel Name (Resolution)] [M3U8_URL]

> **METADATA RULES:** Resolution — take it from the Channel Name if present,
> else infer HD when the URL contains 'master' or 'hd', else [Unspecified].
> tvg-chno — sequential count if not explicitly available. group-title —
> default to Sports for major network feeds, else News.

> **OUTPUT:** A complete M3U Playlist code block, group labeled
> [US/UK Regional]. If fewer feeds are found than the channel file needs,
> prioritize those networks and state the count at the top (e.g.,
> "Found 12/15 feeds").

> **EPG RULES:** Use the verified XMLTV ID whenever available; carry forward
> corrected IDs for the same stream and edition; keep original source IDs for
> unresolved channels; never construct an ID from a label or resolution; keep
> working streams regardless of guide coverage. Generate a staging file and
> follow `epg/EPG-REVIEW.md`; revalidate mappings against the intended guides
> and review conflicts, stale mappings, ID changes and candidate additions
> before replacing any production file.
