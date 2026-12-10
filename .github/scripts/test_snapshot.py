import unittest

import snapshot

REPO = snapshot.REPO


def artifact_metadata(latest, versions=("6.4.0-SNAPSHOT", "6.5.0-SNAPSHOT", "6.4.4-SNAPSHOT")):
    listed = "".join("<version>" + v + "</version>" for v in versions)
    return ("<metadata><groupId>com.rokt</groupId><artifactId>roktsdk</artifactId><versioning><latest>" + latest +
            "</latest><versions>" + listed + "</versions><lastUpdated>20261209120000</lastUpdated></versioning>"
            "</metadata>").encode()


def version_metadata(artifact, version, timestamp, number, extra=""):
    return ("<metadata modelVersion=\"1.1.0\"><groupId>com.rokt</groupId><artifactId>" + artifact + "</artifactId>" +
            extra + "<versioning><snapshot><timestamp>" + timestamp + "</timestamp><buildNumber>" + number +
            "</buildNumber></snapshot></versioning></metadata>").encode()


def repository(latest="6.4.4-SNAPSHOT", sdk=("20261209.120030", "7"), contracts=("20261209.120000", "9"),
               version="6.4.4-SNAPSHOT"):
    pages = {
        REPO + "roktsdk/maven-metadata.xml": artifact_metadata(latest),
        REPO + "roktsdk/" + version + "/maven-metadata.xml": version_metadata("roktsdk", version, *sdk),
        REPO + "roktsdk-contracts/" + version + "/maven-metadata.xml":
            version_metadata("roktsdk-contracts", version, *contracts),
    }
    fetched = []

    def fetch(url):
        fetched.append(url)
        return pages[url]
    return fetch, fetched, pages


class ResolveTest(unittest.TestCase):
    def test_picks_the_latest_publication_not_the_highest_version(self):
        fetch, _, _ = repository()
        self.assertEqual(snapshot.resolve("", fetch),
                         ("6.4.4-SNAPSHOT", "6.4.4-20261209.120030-7", "6.4.4-20261209.120000-9"))

    def test_pins_both_artifacts_to_one_publication_with_their_own_build_numbers(self):
        fetch, _, _ = repository(sdk=("20261209.120030", "3"), contracts=("20261209.120030", "5"))
        self.assertEqual(snapshot.resolve("", fetch)[1:], ("6.4.4-20261209.120030-3", "6.4.4-20261209.120030-5"))

    def test_skips_while_a_newer_publication_is_in_progress(self):
        fetch, _, _ = repository(sdk=("20261209.120030", "7"), contracts=("20261209.130000", "10"))
        self.assertEqual(snapshot.resolve("", fetch), ("6.4.4-SNAPSHOT", None, None))

    def test_reads_roktsdk_before_its_contracts(self):
        fetch, fetched, _ = repository()
        snapshot.resolve("", fetch)
        self.assertEqual([u.split("/com/rokt/")[1] for u in fetched],
                         ["roktsdk/maven-metadata.xml", "roktsdk/6.4.4-SNAPSHOT/maven-metadata.xml",
                          "roktsdk-contracts/6.4.4-SNAPSHOT/maven-metadata.xml"])

    def test_forced_version_skips_the_latest_lookup(self):
        fetch, fetched, _ = repository(latest="6.5.0-SNAPSHOT", version="6.4.4-SNAPSHOT")
        self.assertEqual(snapshot.resolve("6.4.4-SNAPSHOT", fetch)[0], "6.4.4-SNAPSHOT")
        self.assertNotIn(REPO + "roktsdk/maven-metadata.xml", fetched)

    def test_refuses_malformed_forced_versions(self):
        fetch, _, _ = repository()
        for forced in ("6.4.4-SNAPSHOT\n", "6.4.4", "06.4.4-SNAPSHOT", "6.4.4-SNAPSHOT;x", "6.4.4-foo-SNAPSHOT"):
            with self.assertRaises(snapshot.Refused, msg=repr(forced)):
                snapshot.resolve(forced, fetch)

    def test_refuses_a_malformed_latest(self):
        for latest in ("", "6.4.4", "6.4.4-SNAPSHOT\n6.5.0-SNAPSHOT", "6.4.4-20261209.120030-7", "../x-SNAPSHOT"):
            fetch, _, _ = repository(latest=latest)
            with self.assertRaises(snapshot.Refused, msg=repr(latest)):
                snapshot.resolve("", fetch)

    def test_refuses_malformed_builds(self):
        for sdk in (("2026120.120030", "7"), ("20261209.120030", "0"), ("20261209.120030", "7a"), ("", "7"),
                    ("20261209.120030\n1", "7")):
            fetch, _, _ = repository(sdk=sdk)
            with self.assertRaises(snapshot.Refused, msg=repr(sdk)):
                snapshot.resolve("", fetch)

    def test_refuses_hostile_or_mismatched_metadata(self):
        version_url = REPO + "roktsdk/6.4.4-SNAPSHOT/maven-metadata.xml"
        bodies = (
            b"<!DOCTYPE metadata [<!ENTITY x \"y\">]><metadata/>",
            b"<metadata>" + b" " * snapshot.LIMIT + b"</metadata>",
            b"<metadata><groupId>com.rokt</groupId>",
            version_metadata("roktsdk-contracts", "6.4.4-SNAPSHOT", "20261209.120030", "7"),
            version_metadata("roktsdk", "6.4.4-SNAPSHOT", "20261209.120030", "7", "<version>6.5.0-SNAPSHOT</version>"),
        )
        for body in bodies:
            fetch, _, pages = repository()
            pages[version_url] = body
            with self.assertRaises(snapshot.Refused, msg=body[:60]):
                snapshot.resolve("", fetch)


class DecideTest(unittest.TestCase):
    def test_builds_an_unrecorded_build(self):
        self.assertTrue(snapshot.decide("", "6.4.4-20261209.120030-7", recorded=False))

    def test_skips_a_recorded_build_even_after_a_failed_attempt(self):
        self.assertFalse(snapshot.decide("", "6.4.4-20261209.120030-7", recorded=True))

    def test_forced_run_rebuilds_a_recorded_build(self):
        self.assertTrue(snapshot.decide("6.4.4-SNAPSHOT", "6.4.4-20261209.120030-7", recorded=True))

    def test_skips_while_a_publication_is_in_progress_even_when_forced(self):
        self.assertFalse(snapshot.decide("6.4.4-SNAPSHOT", "", recorded=False))


if __name__ == "__main__":
    unittest.main()
