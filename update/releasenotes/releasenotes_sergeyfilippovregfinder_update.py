def run(*, is_main=(__name__ == "__main__")):
    output, data = get_manifest(load_manifest(), "locale.en-US")
    version = data.get("PackageVersion")
    url = data.get("ReleaseNotesUrl")
    
    response = fetch(url, timeout=30)
    
    log(f"Parsing page...")
    soup = BeautifulSoup(response.content, "lxml")
    entries = soup.find_all("li", class_="li-1")
    if not entries:
        raise RuntimeError("Version history section was not found.")
    
    # The text directly inside the outer <li>, like "2.62 (May 24, 2026) [Download"
    labels = [next((text.strip() for text in entry.find_all(string=True, recursive=False)), "") for entry in entries]
    
    if asked_latest_version():
        log(f"Latest version: {labels[0].split(' ', 1)[0]}")
        raise SystemExit
    
    if asked_versions_list():
        log(f"All versions: {' '.join(label.split(' ', 1)[0] for label in labels)}")
        raise SystemExit
    
    for entry, label in zip(entries, labels):
        if label.split(" ", 1)[0] != str(version):
            continue
        
        notes = entry.find("ul", recursive=False)
        if notes is None:
            raise RuntimeError(f"No release notes found for {version}")
        
        release_notes = [label.split("[", 1)[0].strip()]
        for note in notes.find_all("li", recursive=False):
            text = re.sub(r"\s+", " ", note.get_text(" ", strip=True))
            release_notes.append(f"- {to_ascii(text)}")
        
        log(f"Release notes for version {version}:\n{textwrap.indent("\n".join(release_notes), "> ")}")
        create_backup(output)
        log("Writing new release notes...")
        write_release_notes(output, data, release_notes)
        log("Done.")
        break
    else:
        raise RuntimeError(f"Version {version} was not found.")


if __name__ == "__main__":
    from _common import inject_context
    inject_context(globals())
    run()
