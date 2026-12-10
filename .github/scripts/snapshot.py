"""Picks the Rokt Android SDK snapshot build the demo app is built against, and whether to build it."""
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

REPO = "https://central.sonatype.com/repository/maven-snapshots/com/rokt/"
LIMIT = 65536
VERSION_RE = re.compile(r"(0|[1-9][0-9]{0,3})\.(0|[1-9][0-9]{0,3})\.(0|[1-9][0-9]{0,3})-SNAPSHOT")
TIMESTAMP_RE = re.compile(r"[0-9]{8}\.[0-9]{6}")
BUILD_NUMBER_RE = re.compile(r"[1-9][0-9]{0,5}")


class Refused(Exception):
    pass


def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read(LIMIT + 1)


def parse(body, artifact):
    if len(body) > LIMIT or b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
        raise Refused("Refusing the " + artifact + " metadata")
    try:
        root = ET.fromstring(body)
    except ET.ParseError:
        raise Refused("The " + artifact + " metadata is not well-formed") from None
    if root.findtext("groupId") != "com.rokt" or root.findtext("artifactId") != artifact:
        raise Refused("The " + artifact + " metadata names another artifact")
    return root


def latest_version(body):
    version = (parse(body, "roktsdk").findtext("versioning/latest") or "").strip()
    if not VERSION_RE.fullmatch(version):
        raise Refused("The roktsdk metadata names no X.Y.Z-SNAPSHOT as latest")
    return version


def unique_build(body, artifact, version):
    root = parse(body, artifact)
    if root.findtext("version") not in (None, version):
        raise Refused("The " + artifact + " " + version + " metadata names another version")
    timestamp = (root.findtext("versioning/snapshot/timestamp") or "").strip()
    number = (root.findtext("versioning/snapshot/buildNumber") or "").strip()
    if not TIMESTAMP_RE.fullmatch(timestamp) or not BUILD_NUMBER_RE.fullmatch(number):
        raise Refused("The " + artifact + " " + version + " metadata has no valid timestamp and build number")
    return version[: -len("-SNAPSHOT")] + "-" + timestamp + "-" + number, timestamp


def resolve(forced, fetch=fetch):
    """The version, and its roktsdk and roktsdk-contracts builds from one publication, or None for both builds while
    a publication of the version is still in progress."""
    if forced:
        if not VERSION_RE.fullmatch(forced):
            raise Refused("The requested version is not X.Y.Z-SNAPSHOT")
        version = forced
    else:
        version = latest_version(fetch(REPO + "roktsdk/maven-metadata.xml"))
    # Read roktsdk first: a publication deploys roktsdk-contracts before roktsdk.
    sdk, sdk_time = unique_build(fetch(REPO + "roktsdk/" + version + "/maven-metadata.xml"), "roktsdk", version)
    contracts, contracts_time = unique_build(
        fetch(REPO + "roktsdk-contracts/" + version + "/maven-metadata.xml"), "roktsdk-contracts", version)
    if contracts_time > sdk_time:
        return version, None, None
    return version, sdk, contracts


def decide(forced, build, recorded):
    return bool(build) and (bool(forced) or not recorded)


def main(command):
    forced = os.environ.get("FORCED_VERSION", "")
    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        if command == "resolve":
            version, sdk, contracts = resolve(forced)
            if sdk is None:
                print("A publication of " + version + " is in progress; trying again on the next run")
                output.write("version=" + version + "\n")
                return
            print("Snapshot " + version + ": roktsdk " + sdk + ", roktsdk-contracts " + contracts)
            output.write("version=" + version + "\nbuild=" + sdk + "\ncontracts=" + contracts + "\n")
        elif command == "decide":
            new = decide(forced, os.environ.get("SNAPSHOT_BUILD", ""), os.environ.get("CACHE_HIT") == "true")
            if not new:
                print("Nothing new to build")
            output.write("new=" + ("true" if new else "false") + "\n")
        else:
            raise SystemExit("usage: snapshot.py resolve|decide")


if __name__ == "__main__":
    try:
        main(sys.argv[1] if len(sys.argv) == 2 else "")
    except Refused as err:
        raise SystemExit(str(err))
