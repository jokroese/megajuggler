<script lang="ts">
  import {
    animationUrl,
    descriptionPreview,
    type Trick,
    type TrickStatus,
    trickStatus,
  } from "./tricks";

  let {
    trick,
    status,
    knownIds,
    tricksById,
    unlockCount = 0,
    onKnownChange,
  }: {
    trick: Trick;
    status: TrickStatus;
    knownIds: Set<string>;
    tricksById: Map<string, Trick>;
    unlockCount?: number;
    onKnownChange?: (id: string, known: boolean) => void;
  } = $props();

  const STATUS_COLOR: Record<TrickStatus, string> = {
    known: "var(--accent-blue)",
    learnable: "var(--accent-yellow)",
    blocked: "var(--accent-red)",
  };

  let preview = $derived(descriptionPreview(trick.description));
  let known = $derived(status === "known");
  let showKnownToggle = $derived(status !== "blocked");
  let showPath = $derived(trick.prerequisites.length > 0);
  let pathLabel = "Built from";
  let leadsToText = $derived(
    status === "learnable" && unlockCount > 0
      ? `Leads to ${unlockCount} more trick${unlockCount === 1 ? "" : "s"}`
      : null,
  );
  let videoFailed = $state(false);

  type PathNode = {
    key: string;
    label: string;
    connector: "+" | "→" | null;
    shape: "circle" | "square";
    color: string;
    filled: boolean;
  };

  let pathNodes = $derived.by<PathNode[]>(() => {
    const prereqNodes: PathNode[] = trick.prerequisites.map((id, index) => {
      const prereqTrick = tricksById.get(id);
      const prereqStatus: TrickStatus = prereqTrick ? trickStatus(prereqTrick, knownIds) : "blocked";
      const color =
        prereqStatus === "known"
          ? "var(--accent-blue)"
          : prereqStatus === "learnable"
            ? "var(--accent-yellow)"
            : "var(--accent-red)";
      return {
        key: id,
        label: prereqTrick?.title ?? id,
        connector: index > 0 ? "+" : null,
        shape: "circle",
        color,
        filled: prereqStatus === "known",
      };
    });

    const current: PathNode = {
      key: trick.id,
      label: trick.title,
      connector: prereqNodes.length > 0 ? "→" : null,
      shape: "square",
      color: STATUS_COLOR[status],
      filled: status === "known",
    };

    return [...prereqNodes, current];
  });

  function handleToggleKnown() {
    onKnownChange?.(trick.id, !known);
  }

  function handleVideoError() {
    videoFailed = true;
  }
</script>

<article class="trick-card">
  <div class="thumb" class:has-video={!videoFailed}>
    {#if videoFailed}
      <div class="thumb-pattern"></div>
      <span class="thumb-label">Trick animation unavailable</span>
    {:else}
      <video
        class="trick-animation"
        src={animationUrl(trick)}
        autoplay
        loop
        muted
        playsinline
        preload="metadata"
        aria-label={`${trick.title} animation`}
        onerror={handleVideoError}
      >
        This animation couldn't be played.
      </video>
    {/if}
    {#if trick.object_count}
      <span class="balls-chip">{trick.object_count} ball{trick.object_count === 1 ? "" : "s"}</span>
    {/if}
  </div>

  <div class="trick-body">
    <div class="title-row">
      <h3>{trick.title}</h3>
    </div>

    <div class="chip-row">
      {#if showKnownToggle && known}
        <button
          type="button"
          class="known-toggle known"
          onclick={handleToggleKnown}
          aria-pressed="true"
        >
          ✓ Known
        </button>
      {:else if showKnownToggle}
        <button
          type="button"
          class="known-toggle"
          onclick={handleToggleKnown}
          aria-pressed="false"
        >
          I can do this
        </button>
      {/if}
      {#if trick.difficulty}
        <span class="chip">Difficulty {trick.difficulty}/10</span>
      {/if}
      {#if trick.siteswap}
        <code class="chip mono">{trick.siteswap}</code>
      {/if}
    </div>

    {#if showPath}
      <div class="path">
        <div class="path-label">{pathLabel}</div>
        <div class="path-row">
          {#each pathNodes as node (node.key)}
            {#if node.connector}
              <span class="connector">{node.connector}</span>
            {/if}
            <div class="path-node">
              <div
                class="path-shape"
                class:square={node.shape === "square"}
                style={`--node-color:${node.color};background:${node.filled ? node.color : "transparent"}`}
              ></div>
              <span class="path-node-label">{node.label}</span>
            </div>
          {/each}
        </div>
      </div>
    {/if}

    {#if preview}
      <p class="description-preview">{preview}</p>
    {/if}

    <div class="footer">
      <a href={trick.source_url} target="_blank" rel="noreferrer">Open Library of Juggling ↗</a>
      {#if leadsToText}
        <span class="leads-to">{leadsToText}</span>
      {/if}
    </div>
  </div>
</article>

<style>
  .trick-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    overflow: hidden;
    display: flex;
    flex-direction: column;
  }

  .thumb {
    position: relative;
    aspect-ratio: 16 / 10;
    background: var(--surface-alt);
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;
  }

  .thumb.has-video {
    background: white;
  }

  .thumb-pattern {
    position: absolute;
    inset: 0;
    opacity: 0.5;
    background-image: repeating-linear-gradient(
      45deg,
      var(--border) 0,
      var(--border) 6px,
      transparent 6px,
      transparent 10px
    );
  }

  .thumb-label {
    position: relative;
    z-index: 1;
    font-family: "JetBrains Mono", ui-monospace, monospace;
    font-size: 11px;
    color: var(--text-tertiary);
    background: color-mix(in oklch, var(--bg) 70%, transparent);
    padding: 4px 8px;
    border-radius: 6px;
  }

  .trick-animation {
    position: absolute;
    inset: 0;
    inline-size: 100%;
    block-size: 100%;
    object-fit: contain;
  }

  .balls-chip {
    position: absolute;
    z-index: 3;
    top: 8px;
    left: 8px;
    font-size: 11px;
    background: color-mix(in oklch, var(--bg) 80%, transparent);
    padding: 3px 7px;
    border-radius: 6px;
    color: var(--text-secondary);
  }

  .trick-body {
    padding: 16px;
    display: flex;
    flex: 1;
    flex-direction: column;
    min-width: 0;
  }

  .title-row h3 {
    margin: 0;
    font-size: 16px;
    font-weight: 700;
    line-height: 1.3;
  }

  .chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 8px;
    align-items: center;
  }

  .known-toggle {
    flex: none;
    white-space: nowrap;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    border-radius: 999px;
    padding: 4px 10px;
    border: 1.5px solid var(--border-strong);
    background: transparent;
    color: var(--text-secondary);
    font-family: inherit;
  }

  .known-toggle.known {
    border-color: var(--accent-blue);
    background: var(--accent-blue);
    color: white;
  }

  .chip {
    flex: none;
    white-space: nowrap;
    font-size: 11px;
    color: var(--text-secondary);
    background: var(--surface-alt);
    border: 1px solid var(--border);
    padding: 3px 8px;
    border-radius: 999px;
  }

  .chip.mono {
    font-family: "JetBrains Mono", ui-monospace, monospace;
  }

  .path {
    margin-top: 14px;
    padding: 12px 10px;
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 10px;
  }

  .path-label {
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--text-tertiary);
    margin-bottom: 8px;
    font-weight: 600;
  }

  .path-row {
    display: flex;
    align-items: flex-start;
  }

  .connector {
    font-size: 13px;
    font-weight: 600;
    color: var(--node-grey-connector);
    margin-top: 2px;
    flex: none;
    width: 16px;
    text-align: center;
  }

  .path-node {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 5px;
    width: 56px;
    flex: none;
  }

  .path-shape {
    width: 14px;
    height: 14px;
    border-radius: 50%;
    flex: none;
    border: 2px solid var(--node-color);
  }

  .path-shape.square {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border-width: 2.5px;
  }

  .path-node-label {
    font-size: 10px;
    color: var(--text-secondary);
    text-align: center;
    line-height: 1.2;
    max-width: 56px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .description-preview {
    margin: 12px 0 0;
    font-size: 13px;
    line-height: 1.5;
    color: var(--text-secondary);
  }

  .footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    margin-top: auto;
    padding-top: 12px;
  }

  .footer a {
    font-size: 12.5px;
    text-decoration: none;
  }

  .leads-to {
    font-size: 11px;
    color: var(--text-tertiary);
  }
</style>
