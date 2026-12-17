# VPM listing guide

## Publish from your package repository

This example uses a public GitHub repository called **Alice/MyTool**. Alice already publishes a VPM ZIP as a GitHub Release asset. The ZIP contains `package.json` at its root. You can keep your existing release process.

### 1. Configure the listing

In your package repository, choose **Add file → Create new file**. Enter `.github/vpm/source.json` as the filename. Paste the example below, replace the sample values and commit the file to your default branch.

```json
{
    "name": "MyTool",
    "id": "com.alice.mytool.listing",
    "author": { "name": "Alice" },
    "url": "https://alice.github.io/MyTool/index.json",
    "githubRepos": ["Alice/MyTool"]
}
```

| Field | What to use |
| --- | --- |
| `name` | The name visitors see in the catalog. |
| `id` | A unique, stable ID for the listing. Alice uses her package ID with `.listing` appended. |
| `author.name` | Your name or organization. |
| `url` | Your public Pages address followed by `index.json`. For a standard project site, use `https://OWNER.github.io/REPOSITORY/index.json`. Keep the repository name's capitalization. |
| `githubRepos` | The owner and repository from your GitHub URL. For `github.com/Alice/MyTool`, use `Alice/MyTool`. |

### 2. Enable Pages and copy the workflow

1. In your repository, open **Settings → Pages**. Under **Build and deployment → Source**, select **GitHub Actions**.
2. Open [build-listing.yml](../examples/build-listing.yml) and copy the entire file. It already points to a specific template revision.
3. Use **Add file → Create new file** again. Name the file `.github/workflows/build-listing.yml`, paste the workflow unchanged and commit it to the default branch.

### 3. Check the first deployment

Open **Actions → Build VPM listing**. Committing the workflow starts a build. If your first public ZIP became available later or you need to retry, click **Run workflow**, choose the default branch and click **Run workflow** again.

Wait for a green check mark, then verify both addresses with your own owner and repository names.

| Address in Alice's example | Expected result |
| --- | --- |
| `https://alice.github.io/MyTool/` | The catalog shows MyTool and its published version. |
| `https://alice.github.io/MyTool/index.json` | The JSON contains the package ID and ZIP download URL. This is the repository URL for VCC and ALCOMD. |

If the workflow is missing, check the filename and default branch. If a run fails, open the failed step in **Actions** to read the error.

[GitHub Pages settings](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Manual workflow runs](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow)

### Later releases and template updates

Configuration changes and public release events refresh the listing. If your release workflow publishes with `GITHUB_TOKEN`, explicitly dispatch **Build VPM listing** after publication. The [optional release workflow](#publish-a-vpm-package-from-your-repository) supports this with `refresh-listing: true`.

To update the template, review the [template commits](https://github.com/VRCLearn/Template-VPM-Listing/commits/main/) and copy the full 40-character commit ID (SHA) you want. Replace only the text after `publish-listing.yml@` in your workflow. This selects the workflow and site code together.

## Custom index builders

The shared workflow builds the VPM index in Python from public GitHub Releases and direct HTTPS ZIP links. For an existing custom Python index builder, set `index-script` to its repository-relative path. It must accept `--output PATH`. Set `config-flag` if the script also needs the source path, for example `--config`. The optional `indent` input controls JSON indentation for custom indexes. The workflow runs on GitHub.com from the caller's default branch and needs no shared credentials.

## Host a separate catalog

For a catalog aggregating multiple repositories or packages hosted elsewhere, you can also use the same caller in a dedicated repository. To maintain a full copy of the site and workflow sources, follow these steps.

1. Select **Use this template** to create your repository.
2. Edit `source.json`. Set the repository's `name`, `id`, `author`, description, and public HTTPS `url` for `index.json`. Set `infoLink.url` and `infoLink.text` for an optional toolbar link. GitHub addresses use the GitHub icon. Other addresses use the Material website icon. The text becomes the tooltip and accessible name. Use `Source and documentation` for a translated label. The listing uses the public index directory for its Open Graph URL and its light banner for the preview image. Package details link to `documentationUrl` and `changelogUrl` when provided.
3. List public GitHub package repositories in `githubRepos`. For packages hosted elsewhere, use `packages` with its package name and `releases` archive URLs. Each VPM archive must include its Unity `package.json` at the root. [VRChat listing source guide](https://vcc.docs.vrchat.com/guides/create-listing/)
4. Under **Settings → Pages**, select **GitHub Actions** as the source. Run **Build VPM listing** from the default branch.

For example, a direct package entry in `source.json` looks like this.

```json
{
    "packages": [
        {
            "name": "com.alice.mytool",
            "releases": ["https://downloads.example.org/MyTool-1.0.0.zip"]
        }
    ]
}
```

The builder uses the package name and version in each ZIP, including prerelease versions. GitHub drafts and unrelated archives without a root manifest are skipped. Each direct link must match its configured package name. The build rejects conflicting downloads for the same package version, invalid manifests and mismatched GitHub checksums. The download limit is 64 MiB per ZIP and the manifest limit is 1 MiB.

The build reads the root `package.json` of each ZIP to produce `index.json` and bundles a Material 3 site from that index. The VPM index retains all available versions. The build generates `app.js` with the listing data and page interactions. The site displays the highest stable version, or the highest prerelease when a package has no stable version, along with its ZIP download. The main **Add to VCC/ALCOMD** action adds the full repository, and the repository URL can also be copied for manual setup.

Each package row adds a single-package repository. The package details copy the same single-package source URL. The template automatically publishes `<package-id>/index.json` with its own repository ID and URL. The build fails with the affected package ID if it cannot be used as a directory name or conflicts with an existing site path. Each index includes all versions of its package, preserving the ZIP URLs and checksums from the full repository. The selected package version supplies its listing name, optional description, and localized text.

The site also offers a manual `.unitypackage` download when the ZIP and a `.unitypackage` with the same filename stem are attached to the same GitHub Release. The Pages build reads the release assets to add the link to the website data. The VPM `index.json` continues to contain the standard ZIP download metadata.

The default branch builds on push. Release changes in the listing repository also refresh the site. For releases in other repositories, run **Build VPM listing** from the listing repository's Actions tab or set the listing repository's Actions variable `VPM_SCHEDULED_REFRESH` to `true` for a daily refresh.

The build uses the vendored ALCOMD DesktopList and locked Material Web dependencies from the [ALCOMD Extension Listing template](https://github.com/ALCOMD/Template-Extension-Listing). It serves its styles, JavaScript, and license notices locally. The interface supports system, light, and dark appearances and English, Simplified Chinese, Traditional Chinese, Japanese, and Korean. Listings on the same origin share language and appearance preferences.

Use `localizations` in `source.json` to choose what each interface locale displays for the listing title and description. Package authors can add the same field to the root `package.json` in their VPM ZIP, using `displayName` for the package title. Values can include the original wording in any locale. See the [localization format](vpm-localization.md) for the index layout and regional fallback rules.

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

Use Python 3.11 or later and Node.js 24 with npm. Keep the source file beside its relative image assets.

```sh
npm ci --ignore-scripts
python -B tools/build_listing.py --source source.json --output dist/site
python -m http.server 8000 --bind 127.0.0.1 --directory dist/site
```

Open `http://127.0.0.1:8000/`. The preview and Pages both generate the index from the configured release ZIPs, validate the localized fields, and build the site. For the template repository’s own published examples, first generate `.demo-source.json` with `python -B tools/build_demo_release.py config --output .demo-source.json --version 1.0.0`, then pass that file to `--source`.

### Browser layout check

The template checks the built three-package demo in Chrome before uploading the Pages artifact. It covers five languages and fourteen viewport widths, including button grouping, alignment, truncation, and page scrolling. The test dependency is isolated from the website build. To repeat the check with Google Chrome installed and the demo running locally:

```sh
npm ci --prefix tests --ignore-scripts
node tests/check-layout.js http://127.0.0.1:8000/
```

## Template example release

The template repository's `1.0.0` tag runs **Build and publish VPM demo release**. GitHub Actions builds and verifies three VPM ZIPs, three Unity manual import packages, three standalone manifests, and `SHA256SUMS.txt` for all nine files. Each ZIP contains its own unprefixed `package.json`, which is identical to the standalone manifest and the metadata imported by its UnityPackage. The release workflow then runs **Build VPM listing** on the default branch. The Python builder reads the published ZIPs and records their download URLs and SHA-256 digests in the Pages index.

The `1.0.0` demo uses the original English package names for all five interface locales and localized descriptions for Simplified Chinese, Traditional Chinese, Japanese, and Korean. The listing title and description use the values configured in `source.json`.

Run **Build and publish VPM demo release** manually to preview the same ten files as a workflow artifact. For an unpublished preview, build the attachments locally. The builder reads them directly from the directory passed to `--local-release`.

```sh
python -B tools/build_demo_release.py build --output dist/demo-public/releases
```

Generate the preview configuration, build the site, and serve the result with the ZIP files.

```sh
python -B tools/build_demo_release.py config --output .demo-source.json --base-url http://127.0.0.1:8000/
python -B tools/build_listing.py --source .demo-source.json --local-release dist/demo-public/releases --output dist/demo-site
cp -R dist/demo-site/. dist/demo-public/
python -m http.server 8000 --bind 127.0.0.1 --directory dist/demo-public
```

## Publish a VPM package from your repository

Copy [the caller workflow](../examples/release-package.yml) into your package repository under `.github/workflows/release-package.yml`. Replace `@main` in its reusable workflow reference with the template commit you reviewed. The example calls the package repository's own `.github/scripts/build_package.py` using the VRCLearn package builder arguments. Adapt the build step if your package uses a Unity export workflow or a different entry point.

1. Include a root `CHANGELOG.md` in the package ZIP. Add one nonempty `## [X.Y.Z] - YYYY-MM-DD` entry for the release. The workflow publishes that section as the release body. Set the stable version in the Unity `package.json`. The build produces a VPM ZIP, a UnityPackage, a standalone `package.json`, and `SHA256SUMS.txt` covering all three files. The standalone manifest must be byte-identical to the ZIP's root manifest and carry the expected GitHub Release download URL.
2. Run **Build and publish a VPM package** manually with the version to build and verify an Actions artifact.
3. Push a matching bare version tag, such as `1.0.0`, to create the GitHub Release after verification.
4. Add the package repository to the listing's `githubRepos` array. Set `refresh-listing: true` in the caller when that same repository hosts the listing and already has `build-listing.yml` on its default branch. Separate listing repositories can use daily refresh.
