<script lang="ts">
  import { onMount } from "svelte";
  import { browser } from "$app/environment";
  import { goto } from "$app/navigation";
  import { page } from "$app/state";
  import {
    createProgressExport,
    loadKnownIds,
    parseProgressImport,
    saveKnownIds,
    serialiseProgress,
  } from "$lib/progress";
  import TrickCard from "$lib/TrickCard.svelte";
  import {
    availableObjectCounts,
    bucketTricks,
    tricksById as buildTricksById,
    DEFAULT_TRICK_FILTERS,
    type DifficultyFilter,
    filterTricks,
    type Trick,
    type TrickStatus,
    unlockCountsByTrickId,
  } from "$lib/tricks";

  const DIFFICULTIES = new Set<DifficultyFilter>(["all", "easy", "medium", "hard"]);
  const DIFFICULTY_OPTIONS: { key: DifficultyFilter; label: string }[] = [
    { key: "all", label: "All" },
    { key: "easy", label: "Easy" },
    { key: "medium", label: "Medium" },
    { key: "hard", label: "Hard" },
  ];

  const ALL_STATUSES: TrickStatus[] = ["known", "learnable", "blocked"];
  const STATUS_LABEL: Record<TrickStatus, string> = {
    known: "Known",
    learnable: "Learnable",
    blocked: "Blocked",
  };
  type Preset = {
    key: "explore" | "learn" | "practice";
    label: string;
    statuses: TrickStatus[];
    description: string;
  };
  const PRESETS: Preset[] = [
    {
      key: "explore",
      label: "Explore",
      statuses: ["known", "learnable", "blocked"],
      description: "See everything at once — known, learnable, and blocked tricks together.",
    },
    {
      key: "learn",
      label: "Learn next",
      statuses: ["learnable"],
      description: "Just the tricks you're ready for right now.",
    },
    {
      key: "practice",
      label: "Practice",
      statuses: ["known"],
      description: "Tricks you already know, to keep sharp.",
    },
  ];

  function statusSetsEqual(a: TrickStatus[], b: Set<TrickStatus>): boolean {
    return a.length === b.size && a.every((status) => b.has(status));
  }

  let tricks = $state<Trick[]>([]);
  let knownIds = $state<Set<string>>(new Set());
  let isLoading = $state(true);
  let error = $state<string | null>(null);
  let importMessage = $state<string | null>(null);
  let query = $state(DEFAULT_TRICK_FILTERS.query);
  let objectCount = $state<number | "all">(DEFAULT_TRICK_FILTERS.objectCount);
  let difficulty = $state<DifficultyFilter>(DEFAULT_TRICK_FILTERS.difficulty);
  let visibleStatuses = $state<Set<TrickStatus>>(new Set(ALL_STATUSES));
  let settingsOpen = $state(false);
  let settingsButtonEl = $state<HTMLButtonElement | null>(null);
  let settingsMenuEl = $state<HTMLDivElement | null>(null);
  let importInputEl = $state<HTMLInputElement | null>(null);
  let hasReadInitialUrl = $state(false);
  let lastWrittenSearch = $state("");

  let filters = $derived({
    query,
    objectCount,
    difficulty,
  });

  // Keep the local filter state in sync when the user lands on, refreshes,
  // or moves back/forward to a filtered URL.
  $effect(() => {
    const search = page.url.search;
    if (!browser || search === lastWrittenSearch) {
      return;
    }
    readFiltersFromSearchParams(page.url.searchParams);
    lastWrittenSearch = search;
    hasReadInitialUrl = true;
  });

  // Write filter state into the URL.
  $effect(() => {
    const nextSearch = filterSearchParams().toString();
    const nextSearchWithPrefix = nextSearch ? `?${nextSearch}` : "";
    if (!browser || !hasReadInitialUrl || nextSearchWithPrefix === page.url.search) {
      return;
    }
    lastWrittenSearch = nextSearchWithPrefix;
    goto(`${page.url.pathname}${nextSearchWithPrefix}`, {
      keepFocus: true,
      noScroll: true,
      replaceState: false,
    });
  });

  let visibleTricks = $derived(filterTricks(tricks, filters));
  let buckets = $derived(bucketTricks(visibleTricks, knownIds));
  let tricksById = $derived(buildTricksById(tricks));
  let objectCounts = $derived(availableObjectCounts(tricks));
  let unlockCounts = $derived(unlockCountsByTrickId(tricks));

  type TrickSection = {
    key: TrickStatus;
    status: TrickStatus;
    heading: string;
    subheading: string;
    color: string;
    tricks: Trick[];
  };

  let allSectionDefs = $derived<TrickSection[]>([
    {
      key: "known",
      status: "known",
      heading: "Known",
      subheading: "Tricks you already know.",
      color: "var(--accent-blue)",
      tricks: buckets.known,
    },
    {
      key: "learnable",
      status: "learnable",
      heading: "Learn next",
      subheading: "Tricks where you already know every prerequisite.",
      color: "var(--accent-yellow)",
      tricks: buckets.learnable,
    },
    {
      key: "blocked",
      status: "blocked",
      heading: "Blocked",
      subheading: "Tricks where at least one prerequisite is still missing.",
      color: "var(--accent-red)",
      tricks: buckets.blocked,
    },
  ]);

  let sections = $derived(allSectionDefs.filter((section) => visibleStatuses.has(section.key)));

  let statTiles = $derived(
    [
      { key: "known" as const, label: "Known", count: buckets.known.length, color: "var(--accent-blue)" },
      {
        key: "learnable" as const,
        label: "Learnable",
        count: buckets.learnable.length,
        color: "var(--accent-yellow)",
      },
      {
        key: "blocked" as const,
        label: "Blocked",
        count: buckets.blocked.length,
        color: "var(--accent-red)",
      },
    ].map((tile) => ({
      ...tile,
      full: visibleStatuses.has(tile.key),
    })),
  );

  let activePreset = $derived(PRESETS.find((preset) => statusSetsEqual(preset.statuses, visibleStatuses)));
  let modeDescription = $derived(
    activePreset
      ? activePreset.description
      : `Showing ${ALL_STATUSES.filter((status) => visibleStatuses.has(status))
          .map((status) => STATUS_LABEL[status].toLowerCase())
          .join(", ")} tricks.`,
  );

  // Close the settings menu on outside click.
  $effect(() => {
    if (!browser || !settingsOpen) {
      return;
    }

    function handleClick(event: MouseEvent) {
      const target = event.target as Node;
      if (settingsButtonEl?.contains(target) || settingsMenuEl?.contains(target)) {
        return;
      }
      settingsOpen = false;
    }

    document.addEventListener("click", handleClick);
    return () => document.removeEventListener("click", handleClick);
  });

  onMount(async () => {
    readFiltersFromSearchParams(page.url.searchParams);
    lastWrittenSearch = page.url.search;
    hasReadInitialUrl = true;
    knownIds = loadKnownIds();

    try {
      const response = await fetch("/data/tricks.json");
      if (!response.ok) {
        throw new Error(`Failed to load tricks.json: ${response.status}`);
      }
      tricks = await response.json();
    } catch (caught) {
      error = caught instanceof Error ? caught.message : "Failed to load tricks.";
    } finally {
      isLoading = false;
    }
  });

  function readFiltersFromSearchParams(params: URLSearchParams) {
    query = params.get("q") ?? DEFAULT_TRICK_FILTERS.query;
    const balls = params.get("balls");
    objectCount = balls === null || balls === "all" ? "all" : parseObjectCount(balls);
    const urlDifficulty = params.get("difficulty");
    difficulty =
      urlDifficulty && DIFFICULTIES.has(urlDifficulty as DifficultyFilter)
        ? (urlDifficulty as DifficultyFilter)
        : DEFAULT_TRICK_FILTERS.difficulty;
  }

  function parseObjectCount(value: string): number | "all" {
    const parsed = Number(value);
    return Number.isInteger(parsed) && parsed > 0 ? parsed : "all";
  }

  function filterSearchParams(): URLSearchParams {
    const params = new URLSearchParams();
    const trimmedQuery = query.trim();
    if (trimmedQuery) {
      params.set("q", trimmedQuery);
    }
    if (objectCount !== DEFAULT_TRICK_FILTERS.objectCount) {
      params.set("balls", String(objectCount));
    }
    if (difficulty !== DEFAULT_TRICK_FILTERS.difficulty) {
      params.set("difficulty", difficulty);
    }
    return params;
  }

  function setKnown(id: string, known: boolean) {
    const next = new Set(knownIds);
    if (known) {
      next.add(id);
    } else {
      next.delete(id);
    }
    knownIds = next;
    saveKnownIds(knownIds);
  }

  function clearFilters() {
    query = DEFAULT_TRICK_FILTERS.query;
    objectCount = DEFAULT_TRICK_FILTERS.objectCount;
    difficulty = DEFAULT_TRICK_FILTERS.difficulty;
    visibleStatuses = new Set(ALL_STATUSES);
  }

  function selectPreset(preset: Preset) {
    visibleStatuses = new Set(preset.statuses);
  }

  function toggleStatus(status: TrickStatus) {
    if (visibleStatuses.has(status) && visibleStatuses.size === 1) {
      // Keep at least one status visible.
      return;
    }

    const next = new Set(visibleStatuses);
    if (next.has(status)) {
      next.delete(status);
    } else {
      next.add(status);
    }
    visibleStatuses = next;
  }

  function toggleSettings() {
    settingsOpen = !settingsOpen;
  }

  function handleExportClick() {
    settingsOpen = false;
    exportProgress();
  }

  function handleImportClick() {
    settingsOpen = false;
    importInputEl?.click();
  }

  function exportProgress() {
    const json = serialiseProgress(knownIds);
    const blob = new Blob([json], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const exportedAt = createProgressExport(knownIds).exportedAt.slice(0, 10);
    const link = document.createElement("a");
    link.href = url;
    link.download = `megajuggler-progress-${exportedAt}.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  async function importProgress(event: Event) {
    const input = event.currentTarget;
    if (!(input instanceof HTMLInputElement)) {
      return;
    }

    const file = input.files?.[0];
    input.value = "";
    if (!file) {
      return;
    }

    try {
      const importedIds = parseProgressImport(await file.text());
      knownIds = importedIds;
      saveKnownIds(knownIds);
      importMessage = `Imported ${knownIds.size} known trick${knownIds.size === 1 ? "" : "s"}.`;
    } catch (caught) {
      importMessage = caught instanceof Error ? caught.message : "Could not import progress file.";
    }
  }
</script>

<svelte:head>
  <title>Megajuggler</title>
  <meta name="description" content="Track juggling tricks and find what to learn next." />
</svelte:head>

<div class="page">
  <div class="content">
    <header class="app-header">
      <div class="header-left">
        <div class="mark">
          <div class="mark-square" style="background: var(--accent-red)"></div>
          <div class="mark-square" style="background: var(--accent-blue)"></div>
          <div class="mark-square" style="background: var(--accent-yellow)"></div>
          <div class="mark-square" style="background: oklch(28% 0.02 255)"></div>
        </div>
        <div>
          <h1>Megajuggler</h1>
          <p class="tagline">Track what you know, and find what's next.</p>
        </div>
      </div>

      <div class="settings">
        <button
          type="button"
          class="settings-button"
          aria-label="Progress settings"
          bind:this={settingsButtonEl}
          onclick={toggleSettings}
        >
          <span class="settings-dot"></span>
          <span class="settings-dot"></span>
          <span class="settings-dot"></span>
        </button>
        {#if settingsOpen}
          <div class="settings-menu" bind:this={settingsMenuEl}>
            <button type="button" class="settings-menu-item" onclick={handleExportClick}>
              Export progress
            </button>
            <button type="button" class="settings-menu-item" onclick={handleImportClick}>
              Import progress
            </button>
          </div>
        {/if}
        <input
          bind:this={importInputEl}
          type="file"
          accept="application/json,.json"
          class="visually-hidden"
          onchange={importProgress}
        />
      </div>
    </header>

    <nav class="mode-tabs" aria-label="View mode">
      {#each PRESETS as preset (preset.key)}
        <button
          type="button"
          class="mode-tab"
          class:active={activePreset?.key === preset.key}
          onclick={() => selectPreset(preset)}
        >
          {preset.label}
        </button>
      {/each}
    </nav>
    <p class="mode-description">{modeDescription}</p>

    <div class="stat-tiles">
      {#each statTiles as tile (tile.key)}
        <button
          type="button"
          class="stat-tile"
          style={`opacity:${tile.full ? 1 : 0.35}`}
          onclick={() => toggleStatus(tile.key)}
        >
          <div class="stat-bar" style={`background:${tile.color}`}></div>
          <div class="stat-label">{tile.label}</div>
          <div class="stat-count">{tile.count}</div>
        </button>
      {/each}
    </div>

    <div class="filters-card">
      <div class="filters-row">
        <input
          type="search"
          class="search-input"
          bind:value={query}
          placeholder="Search title, ID, or siteswap"
          autocomplete="off"
        />
        <select class="balls-select" bind:value={objectCount} disabled={isLoading}>
          <option value="all">All balls</option>
          {#each objectCounts as count}
            <option value={count}>{count} balls</option>
          {/each}
        </select>
        <fieldset class="difficulty-group">
          <legend class="visually-hidden">Difficulty</legend>
          {#each DIFFICULTY_OPTIONS as opt (opt.key)}
            <button
              type="button"
              class="difficulty-pill"
              class:active={difficulty === opt.key}
              onclick={() => (difficulty = opt.key)}
            >
              {opt.label}
            </button>
          {/each}
        </fieldset>
        <button type="button" class="ghost-button" onclick={clearFilters}>Clear filters</button>
      </div>
    </div>

    {#if importMessage}
      <p class="import-message" role="status">{importMessage}</p>
    {/if}

    {#if isLoading}
      <p class="status-text">Loading tricks…</p>
    {:else if error}
      <p class="status-text" role="alert">{error}</p>
    {:else}
      {#each sections as section (section.key)}
        <section class="trick-section">
          <div class="section-heading-row">
            <div class="section-swatch" style={`background:${section.color}`}></div>
            <h2>{section.heading}</h2>
          </div>
          <p class="section-subheading">{section.subheading}</p>

          {#if section.tricks.length === 0}
            <div class="empty-state">No tricks match the current filters.</div>
          {:else}
            <div class="trick-grid">
              {#each section.tricks as trick (trick.id)}
                <TrickCard
                  {trick}
                  status={section.status}
                  {knownIds}
                  {tricksById}
                  unlockCount={unlockCounts.get(trick.id) ?? 0}
                  onKnownChange={setKnown}
                />
              {/each}
            </div>
          {/if}
        </section>
      {/each}
    {/if}
  </div>
</div>

<style>
  .page {
    min-height: 100vh;
    background: var(--bg);
    padding: 40px 32px 80px;
  }

  .content {
    max-width: 1180px;
    margin: 0 auto;
  }

  .app-header {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 18px;
    margin-bottom: 36px;
  }

  .header-left {
    display: flex;
    align-items: center;
    gap: 18px;
  }

  .settings {
    position: relative;
  }

  .settings-button {
    width: 38px;
    height: 38px;
    border-radius: 10px;
    border: 1px solid var(--border);
    background: var(--surface);
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 3px;
  }

  .settings-dot {
    width: 3px;
    height: 3px;
    border-radius: 50%;
    background: var(--text-secondary);
  }

  .settings-menu {
    position: absolute;
    top: 46px;
    right: 0;
    width: 200px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 6px;
    z-index: 10;
    box-shadow: 0 8px 24px oklch(0% 0 0 / 40%);
  }

  .settings-menu-item {
    display: block;
    width: 100%;
    text-align: left;
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 8px 10px;
    font-size: 13px;
    color: oklch(85% 0.01 255);
    cursor: pointer;
  }

  .settings-menu-item:hover {
    background: var(--surface-alt);
  }

  .mark {
    display: grid;
    grid-template-columns: repeat(2, 16px);
    grid-template-rows: repeat(2, 16px);
    gap: 3px;
    flex: none;
  }

  .mark-square {
    border-radius: 3px;
  }

  .app-header h1 {
    margin: 0;
    font-size: 26px;
    font-weight: 800;
    letter-spacing: -0.01em;
  }

  .tagline {
    margin: 4px 0 0;
    font-size: 14px;
    color: var(--text-secondary);
  }

  .mode-tabs {
    display: flex;
    gap: 6px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 5px;
    margin-bottom: 24px;
    width: fit-content;
  }

  .mode-tab {
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-size: 13.5px;
    font-weight: 600;
    cursor: pointer;
    background: transparent;
    color: var(--text-secondary);
  }

  .mode-tab.active {
    background: oklch(30% 0.02 255);
    color: var(--text-primary);
  }

  .mode-description {
    margin: -16px 0 24px;
    font-size: 13px;
    color: var(--text-tertiary);
  }

  .stat-tiles {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px;
    margin-bottom: 28px;
  }

  .stat-tile {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    position: relative;
    overflow: hidden;
    transition: opacity 0.2s;
    text-align: left;
    cursor: pointer;
    font: inherit;
    color: inherit;
  }

  .stat-bar {
    position: absolute;
    left: 0;
    top: 0;
    bottom: 0;
    width: 4px;
  }

  .stat-label {
    font-size: 12px;
    color: var(--text-tertiary);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-weight: 600;
  }

  .stat-count {
    font-size: 30px;
    font-weight: 800;
    margin-top: 4px;
  }

  .filters-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px 20px;
    margin-bottom: 16px;
  }

  .filters-row {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
  }

  .search-input {
    flex: 1;
    min-width: 220px;
    background: var(--bg);
    border: 1px solid var(--border-input);
    border-radius: 8px;
    padding: 10px 12px;
    color: inherit;
    font-size: 14px;
  }

  .balls-select {
    background: var(--bg);
    border: 1px solid var(--border-input);
    border-radius: 8px;
    padding: 10px 12px;
    color: inherit;
    font-size: 14px;
  }

  .difficulty-group {
    display: flex;
    gap: 4px;
    background: var(--bg);
    border: 1px solid var(--border-input);
    border-radius: 8px;
    padding: 3px;
    margin: 0;
  }

  .visually-hidden {
    position: absolute;
    inline-size: 1px;
    block-size: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }

  .difficulty-pill {
    border: none;
    border-radius: 6px;
    padding: 7px 11px;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    background: transparent;
    color: var(--text-tertiary);
  }

  .difficulty-pill.active {
    background: var(--accent-blue);
    color: white;
  }

  .ghost-button {
    background: transparent;
    border: 1px solid var(--border-strong);
    border-radius: 8px;
    padding: 10px 14px;
    color: var(--text-secondary);
    font-size: 14px;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
  }

  .import-message {
    font-size: 13px;
    color: var(--text-tertiary);
    margin: 0 0 20px;
  }

  .status-text {
    font-size: 14px;
    color: var(--text-secondary);
  }

  .trick-section {
    margin-bottom: 40px;
  }

  .section-heading-row {
    display: flex;
    align-items: baseline;
    gap: 10px;
    margin-bottom: 4px;
  }

  .section-swatch {
    width: 10px;
    height: 10px;
    border-radius: 3px;
  }

  .trick-section h2 {
    margin: 0;
    font-size: 18px;
    font-weight: 700;
  }

  .section-subheading {
    margin: 0 0 16px;
    font-size: 13px;
    color: var(--text-tertiary);
  }

  .empty-state {
    border: 1px dashed var(--border-dashed);
    border-radius: 12px;
    padding: 28px;
    text-align: center;
    color: var(--text-tertiary);
    font-size: 14px;
  }

  .trick-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
    gap: 18px;
  }

  @media (max-width: 640px) {
    .page {
      padding: 24px 16px 60px;
    }
  }
</style>
