def run(*, is_main=(__name__ == "__main__")):
    selfname = Path(__file__).stem
    updater = selfname.lstrip("_").removeprefix("auto_")
    
    log("Checking installer mismatches...")
    ubisoftconnect_dir = Path("manifests\\u\\Ubisoft\\Connect")
    files, urls, packages = check_mismatches(ubisoftconnect_dir)
    for i in range(len(urls) - 1, -1, -1):
        if not urls[i].endswith(".exe"):
            del files[i]
            del urls[i]
            del packages[i]
    log(f"Found {len(packages)} Ubisoft Connect installer hash mismatch(es) to inspect.")
    changes = []
    
    new_versions = []
    for url in urls:
        new_version_check_output = run_with_stream(
            f"powershell -ExecutionPolicy Bypass -File Tools\\InstallerUrlChecker.ps1 {url}"
        )
        new_product_version = cast(re.Match[str], re.search(r"^ProductVersion:\s*(\S+)\s*$", new_version_check_output, re.MULTILINE)).group(1)
        new_versions.append(new_product_version)
    log(f"Resolved {len(new_versions)} Ubisoft Connect version(s).")
    
    for package_name, new_version, file in zip(packages, new_versions, files):
        old_version_folder = Path(file).parent
        package_folder = old_version_folder.parent
        new_version_folder = package_folder / new_version
        update_package(
            updater,
            f"{new_version}",
            replace=str(old_version_folder)
        )
        if old_version_folder.name in get_current_versions(ubisoftconnect_dir)[package_name]:
            options = f"--replace {old_version_folder.name}"
        else:
            options = ""
        log(f"Queueing package submission for {package_name} version: {new_version}")
        submit_package("wingetcreate", new_version_folder, options, restore=package_folder)
        changes.append({"package": package_name, "before": old_version_folder.name, "after": new_version, "submission_key": str(new_version_folder)})
    
    if is_main:
        submit_flush()
    
    return changes

if __name__ == "__main__":
    from _update_all import inject_context
    inject_context(globals())
    run()
