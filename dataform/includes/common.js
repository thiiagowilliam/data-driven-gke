function getPodVersion(podName) {
  return `REGEXP_EXTRACT(${podName}, r'-([a-zA-Z0-9]+)$')`;
}

module.exports = { getPodVersion };
