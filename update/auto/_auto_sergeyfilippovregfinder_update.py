def run(*, is_main=(__name__ == "__main__")):
    selfname = Path(__file__).stem
    updater = selfname.lstrip("_").removeprefix("auto_")
    
    log("Checking releases...")
    regfinder_dir = Path("manifests\\s\\SergeyFilippov\\RegistryFinder")
    existing = {
        folder.name
        for folder in regfinder_dir.iterdir()
        if folder.is_dir()
    }
    latest_folder = regfinder_dir / max(existing, key=version_key)
    check_output = run_with_stream(
        f"\"{sys.executable}\" update\\releasenotes\\releasenotes_{updater}.py {latest_folder} --all-versions"
    )
    versions = cast(re.Match[str], re.search(r"^All versions:\s+(.+)$", check_output, re.MULTILINE)).group(1).split()
    # lowest_version = min(map(version_key, existing))
    lowest_version = version_key("2.10.2") # oldest that works currently
    new_versions = [
        version
        for version in versions
        if version not in existing
        and version_key(version) >= lowest_version
    ]
    new_versions.sort(key=version_key)
    log(f"Found {len(new_versions)} new Registry Finder release(s).")
    changes = []
    
    for new_version in new_versions:
        package_folder = regfinder_dir
        package_name = str.join('.', package_folder.as_posix().split("/")[2:])
        new_version_folder = package_folder / new_version
        update_package(
            updater,
            f"{new_version}"
        )
        run_with_stream(
            f"\"{sys.executable}\" update\\releasenotes\\releasenotes_{updater}.py {new_version_folder} --no-backup"
        )
        log(f"Queueing package submission for {package_name} version: {new_version}")
        submit_package("komac", new_version_folder, restore=new_version_folder)
        changes.append({"package": package_name, "before": "—", "after": new_version, "submission_key": str(new_version_folder)})
    
    if is_main:
        submit_flush()
    
    return changes


if __name__ == "__main__":
    from _update_all import inject_context
    inject_context(globals())
    run()
