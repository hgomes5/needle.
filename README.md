# needle. — Identity Recovery (v0.4.5)

Incremental update over the Unified Metadata patch. Replace the three Python modules and add the regression test. The two workflows continue to call the same metadata pipeline. No changes to the site, scheduling, secrets, Cloudflare or user data.

The existing ListenBrainz release-group request now asks for artist, release and tag metadata. When MusicBrainz release-group lookup fails, the response can restore artist MBIDs and linked social/Wikidata relations if album title, complete artist credit and year all match. Known verified profiles take precedence. No guessed identities. The recovered profiles feed the existing Wikipedia, Fanart.tv and TheAudioDB routines. Known identities are cached normally. This is not a replacement for full MusicBrainz release metadata (track count, duration and production credits may remain missing).

The two MusicBrainz clients share the time of the last request inside the common pipeline and space requests at least 2.2 seconds apart; the existing suspension behavior remains. A shared GitHub runner or provider-wide limit can still return 503. Existing permissions and Discogs expiry/persistence policy are unchanged.

New summary fields count albums with known artist IDs and albums with identity recovered through ListenBrainz in the accumulated cache. The existing `ready_core` still measures core completeness only. Existing review state and caches are preserved.

Run `needle — revisão do catálogo` with batches=4 and restart_refresh=false. Previously attempted incomplete albums remain eligible after their 12-hour retry interval. Publish with the normal workflow after review. Do not delete the catalogue.

Local validation: 29 unit/regression tests passed using the recovered incremental code and mocked provider responses. No live API or production catalogue verification. Run the added test from scripts with `python -m unittest test_identity_recovery`; it uses existing test fixtures.
