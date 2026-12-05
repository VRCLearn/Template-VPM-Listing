# VRCLearn VPM Listing Template

A Material 3 template for publishing a VRChat Package Manager repository. The example lists Filamented and Gesture Manager Pro. Its `index.json` feeds both Creator Companion and ALCOMD.

[Open the example](https://vrclearn.github.io/Template-VPM-Listing/)

## Create a listing

1. Select **Use this template** to create your repository.
2. Edit `source.json`. Set the repository's `name`, `id`, `author`, description, and public HTTPS `url` for `index.json`. Set `infoLink.url` and `infoLink.text` for an optional toolbar link. GitHub addresses use the GitHub icon. Other addresses use the Material website icon. The text becomes the tooltip and accessible name.
3. List public GitHub package repositories in `githubRepos`. For packages hosted elsewhere, use `packages` with its package name and `releases` archive URLs. Each VPM archive must include its Unity `package.json` at the root. Set `bannerUrl` if you want to display a banner. [VRChat listing source guide](https://vcc.docs.vrchat.com/guides/create-listing/)
4. Under **Settings → Pages**, select **GitHub Actions** as the source. Run **Build VPM listing** from the default branch.

The build uses the official VPM listing generator to produce `index.json` and bundles a Material 3 site from that index. The VPM index retains all available versions. The site displays the latest version in VPM version order, along with its ZIP download. Its **Add to VCC/ALCOMD** action opens the VPM repository link, and the repository URL can also be copied for manual setup.

The default branch builds on push. Release changes in the listing repository also refresh the site. For releases in other repositories, run **Build VPM listing** again from the listing repository's Actions tab.

The build uses the vendored ALCOMD DesktopList and locked Material Web dependencies from the [ALCOMD Extension Listing template](https://github.com/ALCOMD/Template-Extension-Listing). It serves its styles, JavaScript, and license notices locally. The interface supports system, light, and dark appearances and English, Simplified Chinese, and Japanese.

## Local preview

Use Python 3.11 or later and Node.js 24. To preview the site from a generated VPM index, run the following commands and serve the output directory over HTTP.

```sh
npm ci --ignore-scripts
python -B tools/build_vpm_site.py --config /path/to/source.json --index /path/to/index.json --output dist/site
node tools/build-material.mjs dist/site
python -m http.server 8000 --bind 127.0.0.1 --directory dist/site
```

Open `http://127.0.0.1:8000/`. To preview a redesign of an existing listing, use its published index, source metadata, and banner. The preview keeps the original index and public installation URL.

## Licensing

The website source is licensed under [AGPL-3.0-only](LICENSE). See [ALCOMD component attribution](vendor/alcomd/SOURCE.md) and the generated `material-licenses.txt` for bundled components and icon artwork. Packages in the example use their own licenses.
