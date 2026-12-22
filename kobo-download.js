(() => {
  const platform = new URLSearchParams(location.search).get("download");
  if (platform !== "linux" && platform !== "windows") return;

  const installer = document.querySelector(`.downloads [data-os="${platform}"]`);
  if (!installer) return;

  // Keep the guide open when the attachment download starts. Remove the query
  // first so refreshing the instructions does not start another download.
  history.replaceState(null, "", location.pathname + location.hash);
  location.assign(installer.href);
})();
