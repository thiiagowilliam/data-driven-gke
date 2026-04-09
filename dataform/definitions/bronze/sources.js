// File: definitions/bronze/sources.js

// Define all raw source tables from the 'gke_logs_original' dataset.
const raw_sources = ["stdout", "stderr", "cloudaudit", "events"];

// Programmatically create a declaration for each source table.
raw_sources.forEach(sourceName => {
  declare({
    database: "resolve-ai-407701",
    schema: "gke_logs_original",
    name: sourceName,
  });
});
