# VRCLearn VPM Listing Template

Publish a VRChat Package Manager repository on GitHub Pages alongside your Unity package. The site lets users add the whole repository or a single package to VCC or ALCOMD.

[View the demo](https://vrclearn.github.io/Template-VPM-Listing/)

## Publish from your package repository

Keep your existing release process. Each public GitHub Release needs a VPM ZIP with `package.json` at its root.

1. Save the following example as `.github/vpm/source.json`. Replace the name, unique listing ID, author, public index URL and GitHub repository with your own values.

    ```json
    {
        "name": "Example Tools",
        "id": "org.example.tools.listing",
        "author": { "name": "Example" },
        "url": "https://example.github.io/tools/index.json",
        "githubRepos": ["example/tools"]
    }
    ```

2. Copy [build-listing.yml](examples/build-listing.yml) to `.github/workflows/build-listing.yml`. Replace `REVIEWED_TEMPLATE_SHA` with the full 40-character SHA of a template commit you reviewed.
3. In **Settings → Pages**, select **GitHub Actions**. Run **Build VPM listing** on the default branch after publishing your first ZIP. Open the configured index URL to verify the listing.

The workflow refreshes the site when the configuration changes or a release event triggers it. If you publish with `GITHUB_TOKEN`, dispatch **Build VPM listing** after publishing. The [optional release workflow](docs/listing-guide.md#publish-a-vpm-package-from-your-repository) supports this with `refresh-listing: true`.

To update the template, review the changes and replace the SHA in `build-listing.yml`. This single reference selects both the workflow and the site code.

## More options

- [Customize colors, banners and icons](docs/listing-guide.md#customize-the-colors) or [translate the listing](docs/vpm-localization.md).
- [List packages from multiple repositories or external hosts](docs/listing-guide.md#host-a-separate-catalog).
- [Preview the site locally](docs/listing-guide.md#local-preview) or [use a custom index builder](docs/listing-guide.md#custom-index-builders).

## Licensing

You can use, modify and distribute the template under your choice of the [MIT License](LICENSE-MIT) or the [Apache License, Version 2.0](LICENSE-APACHE). This choice covers the site, tools, workflows, examples and the ALCOMD code included here. See the [license grant](LICENSE) for the full scope.

You can host commercial and closed-source packages. Each package keeps its own license. Keep the applicable notices with your site. The build includes the template licenses and [component attributions](vendor/alcomd/SOURCE.md) in `material-licenses.txt`.
