def run(*, is_main=(__name__ == "__main__")):
    selfname = Path(__file__).stem
    updater = selfname.lstrip("_").removeprefix("auto_")
    
    log("Checking releases...")
    electron_dir = Path("manifests\\o\\OpenJS\\Electron")
    tracked_majors = {
        folder.name
        for folder in electron_dir.iterdir()
        if folder.is_dir()
    }
    lowest_major = min(int(major) for major in tracked_majors)
    # page back until a whole page is older than the lowest tracked major
    versions = check_releases(
        "electron/electron",
        pages=None,
        until=lambda page: all(int(v.split(".", 1)[0]) < lowest_major for v in page),
    )
    existing = {
        folder.name
        for major in electron_dir.iterdir()
        if major.is_dir()
        for folder in major.iterdir()
        if folder.is_dir()
    }
    new_versions = [
        version
        for version in versions
        if version not in existing
        and version.split(".", 1)[0] in tracked_majors
    ]
    new_versions.sort(key=version_key)
    log(f"Found {len(new_versions)} new Electron release(s).")
    changes = []
    
    for new_version in new_versions:
        package_folder = electron_dir / new_version.split(".", 1)[0]
        package_name = str.join('.', package_folder.as_posix().split("/")[2:])
        new_version_folder = package_folder / new_version
        update_package(
            updater,
            f"{new_version}"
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
