(() => {
  const platform = navigator.userAgentData?.platform || navigator.platform || "";
  const userAgent = navigator.userAgent || "";
  let os;

  // iPads can identify as Macs; Android can identify as Linux.
  if (!/iPad|iPhone|iPod|Windows Phone|IEMobile/i.test(userAgent) &&
      !(/Mac/i.test(platform) && navigator.maxTouchPoints > 1)) {
    if (/Android/i.test(`${platform} ${userAgent}`)) os = "android";
    else if (!navigator.userAgentData?.mobile && !/Mobi|Tablet|Kindle|Silk|Kobo|CrOS/i.test(userAgent)) {
      if (/Linux/i.test(platform)) os = "linux";
      else if (/Win/i.test(platform)) os = "windows";
      else if (/Mac/i.test(platform)) os = "macos";
    }
  }

  const download = document.querySelector(`.download-split [data-os="${os}"]`);
  if (download) {
    const primary = document.querySelector("#primary-download");
    const platformName = os === "windows" ? "Windows" : download.textContent;
    primary.href = download.href;
    primary.title = `Download for ${platformName}`;
    primary.setAttribute("aria-label", primary.title);
    document.querySelector("#download-label").textContent = platformName;
  }

  // The guide starts the selected download after it opens.
  const installer = document.querySelector(`#kobo-install [data-os="${os}"]`);
  if (installer && !(os === "linux" && /arm|aarch/i.test(`${navigator.platform} ${userAgent}`))) {
    document.querySelector("#kobo-install").hidden = true;
    const kobo = document.querySelector("#kobo-download");
    kobo.href = installer.href;
    kobo.hidden = false;
  }
})();
