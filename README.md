# Mali's Atelier

A static Dressmaker lookbook. Open `index.html` for a local preview. GitHub Pages serves the catalogue from the root of the main branch.

## Add new dresses

Export the photos in Dressmaker and finish the corresponding commissions so the game updates its saved thumbnails. The importer reads PNGs and the current slot 1 save. It compares the export to saved thumbnails and uses dress IDs to retrieve patterns, fabrics, accessories and commission details. It prints exports that do not have a strong slot 1 match for review.

With Python, Pillow and NumPy installed, run from the project directory:

```powershell
python build_catalogue.py "C:\path\to\dress-exports" "$env:USERPROFILE\AppData\LocalLow\Cozy Lives\Dressmaker"
```

Review the import results and commit the updated catalogue files. The build writes the catalogue data, browse thumbnails and full-resolution WebP copies. The source exports and game save stay in their original folders. The importer supports an explicit --slot path if more than one Steam account has a slot 1.

The lookbook titles are editorial names. Pattern and material names come from the save. Five alternate photos of Ultraviolet were matched by eye because they use different backdrops.
