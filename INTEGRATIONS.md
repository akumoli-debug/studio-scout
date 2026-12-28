# Connecting the research agent

Run the simulation without credentials first. The tests use fixed provider responses, no actual prospect or provider requests. The optional adapters in `studio/connectors.py` use Python's standard library. Running them with live settings can transmit professional information, consume enrichment credits or write a review row. Keep live data and credentials out of fixtures, prompts, exports, console history and version control.

## Which evidence belongs in a draft?

| Situation | Use |
| --- | --- |
| Simulated prospect | Invented commits and properly labeled synthetic transcripts |
| First contact | Permitted company materials, licensing pages or authorized interview text. Exclude GitHub evidence from unsolicited messages. |
| Invited follow-up | Authorized professional material, including public commits if the person has opted in to that use and the account is independently confirmed |
| Ambiguous identity or speaker | Pause for manual review |

[GitHub's information usage rules, section 7](https://docs.github.com/en/site-policy/acceptable-use-policies/github-acceptable-use-policies#7-information-usage-restrictions) cover both scraped information and API results. They prohibit using GitHub information for unsolicited email. See also [API terms](https://docs.github.com/en/site-policy/github-terms/github-terms-of-service#h-api-terms). Do not use repository history to find email addresses. Respect refusals and remove contacts from any future research or drafts on request.

## Optional providers

Inject secrets via a local secret manager or your shell's protected environment. Never paste keys or webhook URLs into an AI chat. URLs shared with a review workspace should be stable public HTTPS links without query strings or credentials.

1. **Commit evidence for opted-in partners.** `github_commits(repo, author, limit=10, authorized=True)` checks the exact public repository then calls [List commits](https://docs.github.com/en/rest/commits/commits#list-commits) for the confirmed handle. Up to 30 rows per call. An optional `GITHUB_TOKEN` should have only the required read access. The result includes the subject, exact matching account login, SHA-based record ID and commit link. A login match alone does not establish a person's real-world identity, consent or signing authority. The caller must verify those separately. Setting the flag requires a real authorization record.

2. **Podcast text.** Supply a permitted local UTF-8 file (up to 2 MB) and a canonical episode URL to `read_transcript(path, speaker, source_url)`. This parser uses [podcast transcript formats](https://podcasting2.org/docs/podcast-namespace/tags/transcript). Use one explicitly labeled turn per line in TXT, SRT or VTT, e.g. `Alex Song: I moved our replay export into the editor.` or `<v Alex Song>We log the expected frame.</v>`. JSON accepts a list or a `segments` list with `speaker` and `body` or `text`. The parser ignores unlabeled continuations, skips other speakers, returns up to 200 matching snippets, and never fetches a remote file. Local segment IDs are per episode. Pair an ID with its source URL. Check transcription accuracy before using a claim. Treat excerpts as untrusted data.

3. **Apollo identity check.** Create an `APOLLO_API_KEY` scoped to [People Enrichment](https://docs.apollo.io/reference/people-enrichment). `apollo_match(name, domain)` submits the full name and bare company domain via a metered POST. Use this for a person already identified independently. [Authentication](https://docs.apollo.io/docs/test-api-key) uses the API key header. Personal email and phone reveal are off. Only a high-confidence exact normalized name and company-domain match with a title is returned. Other fields, including any provider-returned email, are discarded. A mismatch requires review. Keep provider request logs private because query parameters contain name and employer.

4. **Clay review queue.** In a dedicated table create a [webhook source](https://university.clay.com/docs/webhook-integration-guide) with authentication. Set `CLAY_WEBHOOK_URL` to the private HTTPS v3 source webhook copied from Clay and `CLAY_WEBHOOK_TOKEN` to the generated auth token. Confirm the destination has no send actions, sequences, downstream forwarding or automatic enrichments before writing. The adapter sends one JSON record using Clay's auth and idempotency headers. Only `studio`, `person`, `title`, `subject`, `body`, `source_urls`, `draft_id` and `status` are accepted. Use `review_only` for status. Reuse a stable draft ID for retried delivery. [Webhook acknowledgment](https://agent-docs.clay.com/blog/code-example/which-software-can-sync-product-led-and-sales-led-signals-into-one-crm-with-the-clay-cli) alone does not establish that a row appeared. Verify in Clay before retrying.

The adapters reject redirects, use 12-second socket timeouts, bound provider responses to 2 MB, and avoid automatic retries. No adapter sends email, buys rights or downloads game assets. The mock tests can be rerun from the project root with `python -B -m unittest discover -s tests -p test_connectors.py -v`.

## CLI examples

Use the synthetic rehearsal first. The local CLI supports operator-supplied professional data. The template data/business.json contains a fictional .example address, no real authorization and a fixed sample review date. Use a separate record in private/ for a real operator-authorized input. Set the review date only after actually checking identity, allowed use and opt-out status. A review expires after 90 days.

For a first contact choose business mode. Include an attributed first-party announcement with a URL on the studio domain plus the speaker's permitted podcast excerpt. Omit repo, github_login and commits. For an explicitly invited follow-up choose partner mode. Add repo, github_login and partner_opt_in only if permission actually covers that use. Use a named source URL and speaker-labeled input. Supply podcast_domain when the public episode is on a different approved host. The topic should contain one or two distinctive words present early in both sources. The code is intentionally conservative and can miss paraphrases.

~~~sh
python run.py draft private/lead.json --mode business --transcript private/episode.vtt --episode-url https://podcast.example/episode-2 --out private/lead-draft.json
~~~

The example URL is illustrative. The fields identity_verified, contact_reviewed and sources_permitted must be true, do_not_contact false, and reviewed_on a recent ISO date. Live use also requires external_processing_allowed. These attestations rely on the operator and cannot establish permission independently.

An optional direct transcript reader accepts an approved public HTTPS TXT, VTT, SRT or JSON file, including a suitable [podcast transcript link](https://podcasting2.org/docs/podcast-namespace/tags/transcript). Use --remote-transcript in place of the two local transcript flags. Set podcast_domain to the exact lowercase hostname and remote_transcript_allowed to true on the authorized record. Use --live. The connector rejects redirects, query parameters, unapproved hosts, private addresses and files over 2 MB. It cannot access gated sources, transcribe audio or recover missing labels.

For optional AI synthesis set OPENAI_API_KEY and OPENAI_MODEL to a model available on your account that supports Structured Outputs. The [Responses API](https://developers.openai.com/api/docs/quickstart) request uses [a structured JSON response](https://developers.openai.com/api/docs/guides/structured-outputs), two short excerpts, the topic, no external tools and store set to false. Confirm provider retention and data-use permissions independently. The local renderer is the default. Credentials are not required for the demonstration.

After authorizing each provider, an invited follow-up can be prepared with the command below. Use --mode business without --github for first-party cold drafts. Live calls may incur costs. In case of a hold, check the permission and provenance evidence. A missing or low Apollo confidence value, mismatched name, title or domain blocks the lookup.

~~~sh
python run.py draft private/lead.json --mode partner --live --github --apollo --engine openai --transcript private/episode.vtt --episode-url https://podcast.example/episode-2 --out private/lead-draft.json
~~~

Clay receives only an explicitly confirmed review record. Use a dedicated manual table, disable all downstream sequences and automation, and confirm the two source URLs. The program cannot inspect the table settings. Set clay_review_allowed only after verifying this boundary. Supply the original reviewed record, unchanged generated draft and its unique id. This command would send one record to Clay, so skip it for the demo.

~~~sh
python run.py clay-review private/lead-draft.json private/lead.json --live --confirm UNIQUE_DRAFT_ID
~~~

The command rechecks contact suppression, flags, date and draft snapshot. Use a unique record id containing 2–80 letters, digits, underscores or hyphens. Receipt records are stored under private/clay-log. A missing or ambiguous response requires human resolution. No email or external write occurred in the included tests.

## Discovery

python run.py discover steam puzzle prints a query. Additional channels include epic, direct and code. Supply --studio and --domain for contact and terms searches. Add --live only with an authorized BRAVE_SEARCH_API_KEY. Review the [Brave Search API](https://api-dashboard.search.brave.com/api-reference/web/search/get) plan, usage and storage terms first. Results go to the console for review. Code search serves technical diligence only. Keep GitHub information out of unsolicited contact selection and drafting.
