# Deploy to Vercel

Deployed at https://digital-pathology-slide-heatmap.vercel.app. The site is static, so these steps are all there is.

1. In Vercel choose **Add New, Project** and import the repository.
2. Set **Root Directory** to `web`.
3. Set **Framework Preset** to **Other**. Leave **Build Command** and **Install Command** empty, and **Output Directory** at its default.
4. Press **Deploy**.

After it is up, check:

- The first slide appears with a pink heat map, and **Whole slide** shows a percentage.
- Zooming in sharpens the picture and shows small circles around the cells.
- **Drop five** adds five numbered fields and a table.
- **What we measured** shows its charts.

`web/vercel.json` sets the security headers. The page loads nothing from other sites and needs no keys.
The slide pictures are CC BY 4.0, so keep the credit line under the slide and the list on **How it works**.
