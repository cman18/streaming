# Sports channel and feed discovery

Search the web for an exhaustive list of additional sports channels and feeds for [us-filtered-houston.m3u](../us-filtered-houston.m3u). ESPN, FOX Sports, NBCSN, TNT/Turner, CBS Sports, Sky Sports, and HLN are existing network families. Include newly discovered networks and new feeds for existing networks.

## Search and inclusion rules

1. Search US sources first. Include an international feed only when US feeds lack equivalent coverage. Start with broadcaster and league pages, sports schedules, public M3U indexes, GitHub, and community sources.
2. Include all discovered feed variants within scope. Check HD and SD, regional splits, language feeds such as Deportes, and sport-specific channels such as F1, golf, and boxing.
3. Prioritize live multi-sport channels, then live sport-specific channels, then highlights-only feeds. Include highlights-only feeds at lower priority.
4. Keep potentially overlapping results in the research table and flag aliases, simulcasts, shared URLs, and other suspected overlaps. Distinct feeds of the same network can all be added. When applying the results to the M3U, skip exact duplicate feeds.
5. Include candidates regardless of current playback. If the manifest is unknown, enter `Unknown`. If playback status is known, record it in the table. Capture the source for each row so the channel identity and URL can be checked.
6. Use the already identified list below to skip unchanged entries. Include a newly discovered variant as its own row, and include a previously identified entry when correcting its name, identity, or feed details.

## Research output

Return concise tables only, with no prose between tables and no emoji. Put US results first and international results second. For international rows, state the coverage unavailable from a US feed. Every row needs the channel or feed name, slug, and direct URL or manifest field.

Use the existing `channels.json` format if a reference is supplied. The local repository has no such file, so use provisional lowercase, hyphen-separated slugs and copy source manifest URLs as published. Keep the feed URL separate from its citation.

| Name | Slug | Stream URL or manifest | Coverage and variant | Potential overlap or correction | Source |
|---|---|---|---|---|---|

## Already identified

ESPN, ESPN HD, ESPN Deportes, ESPNU, ESPN College, ESPN+, ESPN News, ESPN International, FOX Sports, FOX Sports HD, FS1, FOX College, FOX Soccer, FOX Sports 2, FOX Sports Regional, NBC Sports, NBCSN, NBC Sports HD, NBC Prime, TNT Sports, TNT Sports HD, Turner Sports, TBS Sports, CNN Sports, CBS Sports Network, CBS HD, CBS Sportsline, Discovery Sports, Discovery HD, TruTV Sports, Paramount Network, Sky Sports Main Event, Sky Sports Football, Sky Sports Premier League, Sky Sports F1, Sky Sports Golf, Sky Sports Boxing, Sky Sports Cricket, Sky Sports Racing, Sky Sports HD, Eurosport, Eurosport HD, Eurosport 1, Eurosport 2, BBC Sport, BBC Sport HD, BBC Sport Football, BBC Sport Cricket, beIN Sports, beIN Sports HD, beIN Sports 2, beIN Sports Football, beIN Sports Basketball, DAZN, DAZN HD, Fox Sports Europe, Fox Sports UK, ESPN International HD, UFC TV, TNT Sports MMA, Showtime Sports, Showtime Boxing, MLB Network, NHL Network, MLS Sports Network, NBA Sports Network, Golf Channel, HLN, HLN Prime, HLN Today, VTV Sports, NFL Network.

## Next step

Start the US web search with live multi-sport channels. Expand through regional, language, resolution, and sport-specific variants, then search for eligible international coverage. Deliver the resulting tables before applying additions to the playlist.
