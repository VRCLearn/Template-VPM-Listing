# VRCLearn VPM Listing Template

A Material 3 template for publishing a VRChat Package Manager repository. The example lists three metadata-only packages for Avatar, World, and general Unity projects. Its `index.json` feeds both Creator Companion and ALCOMD.

[Open the example](https://vrclearn.github.io/Template-VPM-Listing/)

## Host a listing in your package repository

Keep the Unity package, its release workflow and its VPM site in the same GitHub repository. The site reads published ZIPs and does not create package releases.

1. Create `.github/vpm/source.json`. Replace the example values below, including the public Pages URL. The repository ID identifies the listing. Each ZIP must contain its own Unity `package.json` at the root.
2. Copy [the listing caller](examples/build-listing.yml) to `.github/workflows/build-listing.yml`. Replace `REVIEWED_TEMPLATE_SHA` with the full 40-character commit SHA of this template that you reviewed. That one pin selects both the workflow and the site code.
3. Under **Settings → Pages**, select **GitHub Actions**. Once your first public package release is available, run **Build VPM listing** on the default branch. The example also refreshes on configuration changes and public release events. If your release workflow uses `GITHUB_TOKEN`, dispatch the listing workflow explicitly after publishing, as shown in the package release section below.

```json
{
    "name": "Example Tools",
    "id": "org.example.tools.listing",
    "author": { "name": "Example" },
    "url": "https://example.github.io/tools/index.json",
    "githubRepos": ["example/tools"]
}
```

The shared workflow uses the official VPM generator by default. For an existing custom Python index builder, set `index-script` to its repository-relative path. It must accept `--output PATH`. Set `config-flag` if the script also needs the source path, for example `--config`. The optional `indent` input controls JSON indentation for custom indexes. The workflow runs on GitHub.com from the caller's default branch and needs no shared credentials.

### Review and apply template updates

Use [the standalone update tool](tools/update_listing.py) with Python 3.11+ and Git. Pass one or more local package checkouts. With no path it checks the current directory. The default command prints comparison links without modifying files. Review the changes, then use the same full SHA for all selected callers.

```sh
python tools/update_listing.py ../tools ../another-package
python tools/update_listing.py ../tools ../another-package --revision FULL_REVIEWED_SHA --apply
```

The tool updates only the pinned `publish-listing.yml` reference. It does not stage, commit, push, or change package releases. A standalone copy of the template using a local workflow manages its own source files instead.

## Host a separate catalog

For a catalog aggregating multiple repositories or packages hosted elsewhere, you can also use the same caller in a dedicated repository. To maintain a full copy of the site and workflow sources, follow these steps.

1. Select **Use this template** to create your repository.
2. Edit `source.json`. Set the repository's `name`, `id`, `author`, description, and public HTTPS `url` for `index.json`. Set `infoLink.url` and `infoLink.text` for an optional toolbar link. GitHub addresses use the GitHub icon. Other addresses use the Material website icon. The text becomes the tooltip and accessible name. Use `Source and documentation` for a translated label. The listing uses the public index directory for its Open Graph URL and its light banner for the preview image. Package details link to `documentationUrl` and `changelogUrl` when provided.
3. List public GitHub package repositories in `githubRepos`. For packages hosted elsewhere, use `packages` with its package name and `releases` archive URLs. Each VPM archive must include its Unity `package.json` at the root. [VRChat listing source guide](https://vcc.docs.vrchat.com/guides/create-listing/)
4. Under **Settings → Pages**, select **GitHub Actions** as the source. Run **Build VPM listing** from the default branch.

The build uses the official VPM listing generator to produce `index.json` and bundles a Material 3 site from that index. The VPM index retains all available versions. The build generates `app.js` with the listing data and page interactions. The site displays the highest stable version, or the highest prerelease when a package has no stable version, along with its ZIP download. The main **Add to VCC/ALCOMD** action adds the full repository, and the repository URL can also be copied for manual setup.

Each package row adds a single-package repository. The package details copy the same single-package source URL. The template automatically publishes `<package-id>/index.json` with its own repository ID and URL. The build fails with the affected package ID if it cannot be used as a directory name or conflicts with an existing site path. Each index includes all versions of its package, preserving the ZIP URLs and checksums from the full repository. The selected package version supplies its listing name, optional description, and localized text.

The site also offers a manual `.unitypackage` download when the ZIP and a `.unitypackage` with the same filename stem are attached to the same GitHub Release. The Pages build reads the release assets to add the link to the website data. The VPM `index.json` continues to contain the standard ZIP download metadata.

The default branch builds on push. Release changes in the listing repository also refresh the site. For releases in other repositories, run **Build VPM listing** from the listing repository's Actions tab or set the listing repository's Actions variable `VPM_SCHEDULED_REFRESH` to `true` for a daily refresh.

The build uses the vendored ALCOMD DesktopList and locked Material Web dependencies from the [ALCOMD Extension Listing template](https://github.com/ALCOMD/Template-Extension-Listing). It serves its styles, JavaScript, and license notices locally. The interface supports system, light, and dark appearances and English, Simplified Chinese, Traditional Chinese, Japanese, and Korean. Listings on the same origin share language and appearance preferences.

Use `localizations` in `source.json` to choose what each interface locale displays for the listing title and description. Package authors can add the same field to the root `package.json` in their VPM ZIP, using `displayName` for the package title. Values can include the original wording in any locale. See the [localization format](docs/vpm-localization.md) for the index layout and regional fallback rules.

## Customize the colors

Set optional `theme.color` to a six-digit hex color and `theme.variant` to an ALCOMD scheme. The build generates both light and dark Material 3 colors from the same seed. With no customization, the site uses the desktop defaults of `#6CB6FF` and `vibrant`.

```json
{
    "theme": {
        "color": "#5F8A62",
        "variant": "tonal-spot"
    }
}
```

The variants are `vibrant`, `tonal-spot`, `fidelity`, `monochrome`, `neutral`, `expressive`, `content`, `rainbow`, and `fruit-salad`. Put these fields in `source.json` before building the site.

### Banner and favicon

Both images are optional. Declare them in `source.json`.

```json
{
    "bannerUrl": "assets/banner.png",
    "bannerDarkUrl": "assets/banner-dark.png",
    "faviconUrl": "assets/favicon.png",
    "faviconDarkUrl": "assets/favicon-dark.png"
}
```

Without a dark image, the corresponding default image is used in both modes. Each dark image requires its default field. Both images follow the page’s Light, Dark, or System appearance setting. The banner keeps the same 5:1 area in every mode.

Use HTTP(S) URLs or files relative to `source.json`. Local banners support AVIF, GIF, JPEG, PNG, and WebP. Local favicons support ICO and PNG. Each local file can be up to 8 MiB and is copied to the published site.

## Local preview

Use Git, the .NET 8 SDK, Python 3.11 or later, and Node.js 24. Run the same build as GitHub Pages with the same VPM generator revision. Keep the source file beside its relative image assets.

```sh
npm ci --ignore-scripts
git clone https://github.com/vrchat-community/package-list-action.git dist/vpm-generator
git -C dist/vpm-generator checkout --detach cb31c3b5d17d1070d7741c61de2ca1b219224039
python -B tools/build_listing.py --source source.json --generator dist/vpm-generator --output dist/site
python -m http.server 8000 --bind 127.0.0.1 --directory dist/site
```

Open `http://127.0.0.1:8000/`. The preview and Pages both generate the index from the configured release ZIPs, restore the localized fields, and build the site. For the template repository’s own published examples, first generate `.demo-source.json` with `python -B tools/build_demo_release.py config --output .demo-source.json --version 1.0.0`, then pass that file to `--source`.

### Browser layout check

The template checks the built three-package demo in Chrome before uploading the Pages artifact. It covers five languages and fourteen viewport widths, including button grouping, alignment, truncation, and page scrolling. The test dependency is isolated from the website build. To repeat the check with Google Chrome installed and the demo running locally:

```sh
npm ci --prefix tests --ignore-scripts
node tests/check-layout.js http://127.0.0.1:8000/
```

## Template example release

The template repository's `1.0.0` tag runs **Build and publish VPM demo release**. GitHub Actions builds and verifies three VPM ZIPs, three Unity manual import packages, three standalone manifests, and `SHA256SUMS.txt` for all nine files. Each ZIP contains its own unprefixed `package.json`, which is identical to the standalone manifest and the metadata imported by its UnityPackage. The release workflow then runs **Build VPM listing** on the default branch. The official VPM generator reads the published ZIPs and records their download URLs and SHA-256 digests in the Pages index.

The `1.0.0` demo uses the original English package names for all five interface locales and localized descriptions for Simplified Chinese, Traditional Chinese, Japanese, and Korean. The listing title and description use the values configured in `source.json`.

Run **Build and publish VPM demo release** manually to preview the same ten files as a workflow artifact. To preview unpublished packages locally, use the generator checkout above. Build the attachments and start a loopback server so the official generator can read the ZIPs.

```sh
python -B tools/build_demo_release.py build --output dist/demo-public/releases
python -m http.server 8000 --bind 127.0.0.1 --directory dist/demo-public
```

In a second terminal, generate the source with loopback download URLs, build the site, and copy the result into the directory the server is serving.

```sh
python -B tools/build_demo_release.py config --output .demo-source.json --base-url http://127.0.0.1:8000/
python -B tools/build_listing.py --source .demo-source.json --generator dist/vpm-generator --local-release dist/demo-public/releases --output dist/demo-site
cp -R dist/demo-site/. dist/demo-public/
```

## Publish a VPM package from your repository

Copy [the caller workflow](examples/release-package.yml) into your package repository under `.github/workflows/release-package.yml`. Replace `@main` in its reusable workflow reference with the template commit you reviewed. The example calls the package repository's own `.github/scripts/build_package.py` using the VRCLearn package builder arguments. Adapt the build step if your package uses a Unity export workflow or a different entry point.

1. Include a root `CHANGELOG.md` in the package ZIP. Add one nonempty `## [X.Y.Z] - YYYY-MM-DD` entry for the release. The workflow publishes that section as the release body. Set the stable version in the Unity `package.json`. The build produces a VPM ZIP, a UnityPackage, a standalone `package.json`, and `SHA256SUMS.txt` covering all three files. The standalone manifest must be byte-identical to the ZIP's root manifest and carry the expected GitHub Release download URL.
2. Run **Build and publish a VPM package** manually with the version to build and verify an Actions artifact.
3. Push a matching bare version tag, such as `1.0.0`, to create the GitHub Release after verification.
4. Add the package repository to the listing's `githubRepos` array. Set `refresh-listing: true` in the caller when that same repository hosts the listing and already has `build-listing.yml` on its default branch. Separate listing repositories can use daily refresh.

## Licensing

You can use, modify and distribute the template under your choice of the [MIT License](LICENSE-MIT) or the [Apache License, Version 2.0](LICENSE-APACHE). This choice covers the site, tools, workflows, examples and the ALCOMD code included here. See the [license grant](LICENSE) for the full scope.

You can host commercial and closed-source packages. Each package keeps its own license. Keep the applicable notices with your site. The build includes the template licenses and [component attributions](vendor/alcomd/SOURCE.md) in `material-licenses.txt`.
