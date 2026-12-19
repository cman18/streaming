> Read `/Users/coffee/Documents/Projects/streaming/search/plan.md` and execute the research it describes. Use `/Users/coffee/Documents/Projects/streaming/us-filtered-houston.m3u` and the plan’s **Already identified** list as references.
>
> Search the web for additional sports networks and distinct feeds for existing networks. Start with US feeds, prioritizing live multi-sport, then live sport-specific, then highlights-only. Include international feeds only where US feeds lack equivalent coverage. Look for HD, SD, regional, language, and sport-specific variants.
>
> Keep candidates regardless of playback status. Flag potential overlaps, aliases, simulcasts, and shared URLs. Skip unchanged entries from the already-identified list, but include corrections and newly found variants. Use a published direct stream URL or manifest where available and `Unknown` otherwise. Cite the source for each row.
>
> Return only concise Markdown tables, US first and international second. Use these columns: **Name | Slug | Stream URL or manifest | Coverage and variant | Potential overlap or correction | Source**. For international feeds, state what coverage the US feeds lack. Use provisional lowercase, hyphenated slugs if no `channels.json` reference is available.
>
> Deliver the tables for review before editing the playlist.

---

[ACT AS A SPECIALIZED IPTV AGGREGATOR/FILTER.]

GOAL: Find a curated list of at least 15 unique M3U8 feeds that meet the following criteria:

FILTERS:
Network Focus: Must primarily cover ESPN, FOX Sports, NBCSN, CBS Sports, Sky Sports, HLN.TNT Sports and CBS Sports.
Geographic Focus: Must be United States (US) or United Kindom (UK) regional feeds.
Source Quality: Must be a direct link from a third-party site/aggregator (not a primary domain feed). Example sites to include are reddit.com and github.com
ACTION: Search for and fetch these feeds.
TIME BUDGET: Complete all searching and fetching within **15 minutes** (change this number to adjust the limit). If time runs out first, deliver what you have using the fallback count note.
SOURCE LEDGER: Read `search/searched-sources.md` first and skip any source listed there. Append every new source consulted to that file before finishing.

MANDATORY M3U Structure: #EXTINF:-1 tvg-id="[Verified XMLTV ID or original source ID]" tvg-logo="[Logo_URL]" group-title="[Group]" tvg-chno="[No]" channel-number="[No]",[Channel Name (Resolution)] [M3U8_URL]

OUTPUT FORMAT: Deliver the result as a complete M3U Playlist code block, clearly labeling the Group as [US/UK Regional].

-- 

# Ollam refined

[ACT AS A SPECIALIZED IPTV AGGREGATOR/FILTER.]

GOAL: Find a curated list of at least 15 unique M3U8 feeds that meet the following criteria.

FILTERS:

Network Focus: Must have a primary feed for ESPN, FOX Sports, NBCSN, CBS Sports, Sky Sports, HLN, and TNT Sports.
Geographic Focus: Must be US, UK, or Canada (CA) regional feeds.
Source Quality: Must be a direct link from a third-party site/aggregator (e.g., reddit.com, github.com, or a verified IPTV service list).
ACTION: Search for and fetch these feeds.
TIME BUDGET: Complete all searching and fetching within **15 minutes** (change this number to adjust the limit). If time runs out first, deliver what you have using the fallback count note.
SOURCE LEDGER: Read `search/searched-sources.md` first and skip any source listed there. Append every new source consulted to that file before finishing.

MANDATORY M3U Structure: #EXTINF:-1 tvg-id="[Verified XMLTV ID or original source ID]" tvg-logo="[Logo_URL]" group-title="[Group]" tvg-chno="[No]" channel-number="[No]",[Channel Name (Resolution)] [M3U8_URL]

METADATA RULES:

Resolution: Prioritize resolution found in the Channel Name (e.g., 'HD'). If not present, assume HD if the M3U8 URL contains 'master' or 'hd'. Otherwise, default to [Unspecified].
Channel Number ([No]): Use the sequential count of the channel in the final list if tvg-chno is not explicitly available.
Group: Use the group-title provided, but if it is empty, default to Sports if the channel is a major network feed, or News otherwise.
OUTPUT FORMAT: Deliver the result as a complete M3U Playlist code block, clearly labeling the Group as [US/UK Regional].

FALLBACK INSTRUCTIONS: If fewer than 15 feeds are found, prioritize meeting the Network Focus and Geographic Focus, and explicitly note the count (e.g., "Found 12/15 feeds") at the very top of the output.

---

# More strick, networks I know can care about only

[ACT AS A SPECIALIZED IPTV AGGREGATOR/FILTER.]

GOAL: Find a curated list of at least 15 unique M3U8 feeds that meet the following criteria.

FILTERS:

Network Focus: Strictly must include a feed for each of the following networks: ESPN, FOX Sports, NBCSN, DAZN, CBS Sports, Sky Sports, HLN, and TNT Sports. Any feed listed must be one of these networks or a direct affiliate/sub-channel of one of these networks.
Geographic Focus: Must be US, UK, or Canada (CA) regional feeds.
Source Quality: Must be a direct link from a third-party site/aggregator (e.g., reddit.com, github.com, or a verified IPTV service list).
ACTION: Search for and fetch these feeds.
TIME BUDGET: Complete all searching and fetching within **15 minutes** (change this number to adjust the limit). If time runs out first, deliver what you have using the fallback count note.
SOURCE LEDGER: Read `search/searched-sources.md` first and skip any source listed there. Append every new source consulted to that file before finishing.

MANDATORY M3U Structure: #EXTINF:-1 tvg-id="[Verified XMLTV ID or original source ID]" tvg-logo="[Logo_URL]" group-title="[Group]" tvg-chno="[No]" channel-number="[No]",[Channel Name (Resolution)] [M3U8_URL]

METADATA RULES:

Resolution: Prioritize resolution found in the Channel Name. If not present, assume HD if the M3U8 URL contains 'master' or 'hd'. Otherwise, default to [Unspecified].
Channel Number ([No]): Use the sequential count of the channel in the final list if tvg-chno is not explicitly available.
Group: Use the group-title provided, but if it is empty, default to Sports if the channel is a major network feed.
OUTPUT FORMAT: Deliver the result as a complete M3U Playlist code block, clearly labeling the Group as [US/UK Regional].

FALLBACK INSTRUCTIONS: If fewer than 15 feeds are found, prioritize meeting the Network Focus and Geographic Focus, and explicitly note the count (e.g., "Found 12/15 feeds") at the very top of the output.
## EPG rules for every playlist generation

Use the verified XMLTV ID whenever available. Carry forward corrected IDs for the same stream and edition. Keep original source IDs for unresolved channels and leave missing IDs unset. Never construct an ID from a label or video resolution. Keep working streams regardless of guide coverage.

Generate a staging file and follow [the EPG workflow](../epg/EPG-REVIEW.md). Revalidate repository mappings against the intended guides on each generation. Review conflicts, stale mappings, changes to existing IDs and candidate additions before replacing any production file.
