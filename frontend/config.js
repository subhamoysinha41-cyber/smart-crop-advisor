/*
 * Local previews use the local FastAPI server.
 * Hosted GitHub Pages previews use the Render API service.
 */
if (
  window.location.protocol === "file:" ||
  window.location.hostname === "localhost" ||
  window.location.hostname === "127.0.0.1"
) {
  window.SMART_CROP_API_BASE = "http://127.0.0.1:8000";
} else {
  window.SMART_CROP_API_BASE =
    "https://smart-crop-advisor-api-dtcp.onrender.com";
}
