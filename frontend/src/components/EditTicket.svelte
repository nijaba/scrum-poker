<script lang="ts">
  import type { RoomConnection } from "../lib/room.svelte";
  import type { Snapshot } from "../lib/types";

  // Edit in Jira: the current ticket's description (Markdown), priority and a new comment
  // (design.md, "Editing a ticket from the room"). The server checks everything again.
  let { snap, room }: { snap: Snapshot; room: RoomConnection } = $props();

  let dialog = $state<HTMLDialogElement | null>(null);
  let key = $state("");
  let original = $state("");
  let lost = $state<string[]>([]);
  let originalPriority = $state<string | null>(null);
  let description = $state("");
  let priority = $state("");
  let comment = $state("");
  let askLoss = $state(false); // the second step: saving drops what Markdown cannot hold
  let problem = $state<string | null>(null);
  let pending = $state(false);
  let sentAt = 0;

  const where = $derived(snap.demo ? "the demo backlog" : "Jira");
  const moved = $derived(open() && snap.ticket?.key !== key);
  const lostText = $derived(lost.join(", "));

  function open(): boolean {
    return dialog?.open ?? false;
  }

  function start(): void {
    const edit = snap.edit;
    if (!edit) return;
    key = edit.key;
    original = description = edit.markdown;
    lost = edit.lost;
    originalPriority = edit.priority_id;
    priority = edit.priority_id ?? "";
    comment = "";
    askLoss = false;
    problem = null;
    pending = false;
    room.editOptions = null;
    room.send({ type: "edit_options" });
    dialog?.showModal();
  }

  function save(acceptLoss = false): void {
    const message: Record<string, unknown> = { type: "edit_ticket", key };
    const describing = description !== original;
    if (describing) message.description = description;
    if (priority && priority !== (originalPriority ?? "")) message.priority_id = priority;
    if (comment.trim()) message.comment = comment;
    if (Object.keys(message).length === 2) {
      problem = "Nothing changed.";
      return;
    }
    if (describing && lost.length && !acceptLoss) {
      askLoss = true;
      return;
    }
    if (acceptLoss) message.accept_loss = true;
    problem = null;
    pending = true;
    sentAt = room.reply?.seq ?? 0;
    room.send(message);
  }

  $effect(() => {
    const reply = room.reply;
    if (!pending || !reply || reply.seq <= sentAt) return;
    pending = false;
    if (reply.kind === "notice") {
      dialog?.close();
    } else {
      askLoss = false;
      problem = reply.text; // the dialog keeps what was typed
    }
  });
</script>

{#if snap.edit}<button
  class="btn"
  type="button"
  disabled={!snap.ticket}
  title="Change this ticket's description or priority, or comment on it, in {where}"
  onclick={start}>Edit in Jira</button
  >{/if}
<dialog class="edit" bind:this={dialog} aria-labelledby="edit-title">
  <h2 id="edit-title">Edit {key} in {where}</h2>
  {#if moved}
    <p class="warning" role="status">The room has moved on to another ticket.</p>
  {/if}
  <label class="field">
    <span>Priority</span>
    {#if room.editOptions === null}
      <select disabled><option>Loading…</option></select>
    {:else if room.editOptions.error}
      <select disabled><option>{snap.ticket?.priority ?? "None"}</option></select>
      <span class="hint">{room.editOptions.error}</span>
    {:else}
      <select bind:value={priority} disabled={askLoss}>
        {#if !originalPriority}<option value="">None</option>{/if}
        {#each room.editOptions.priorities as p (p.id)}
          <option value={p.id}>{p.name}</option>
        {/each}
      </select>
    {/if}
  </label>
  <label class="field">
    <span>Description</span>
    <textarea rows="10" bind:value={description} disabled={askLoss} spellcheck="true"></textarea>
    <span class="hint"
      >Markdown: **bold**, *italic*, `code`, [link](https://…), - lists, # headings. A new line is a
      line break.</span
    >
  </label>
  {#if lost.length && !askLoss}
    <p class="hint lost">
      This description has formatting Markdown cannot hold: {lostText}. Changing it drops them.
    </p>
  {/if}
  <label class="field">
    <span>Add a comment</span>
    <textarea rows="3" bind:value={comment} disabled={askLoss}></textarea>
  </label>
  {#if problem}
    <p class="warning" role="alert">{problem}</p>
  {/if}
  {#if askLoss}
    <p class="warning" role="alert">
      <strong>Saving drops {lostText}</strong> from {key}'s description. {snap.demo
        ? ""
        : "Jira keeps the old description in the ticket's history."}
    </p>
    <div class="confirm-actions">
      <button class="btn" type="button" onclick={() => (askLoss = false)}>Back</button>
      <button class="btn btn-primary" type="button" disabled={pending} onclick={() => save(true)}
        >Save and drop them</button
      >
    </div>
  {:else}
    <div class="confirm-actions">
      <button class="btn" type="button" onclick={() => dialog?.close()}>Cancel</button>
      <button
        class="btn btn-primary"
        type="button"
        disabled={pending || moved}
        onclick={() => save()}>{pending ? "Saving…" : `Save in ${snap.demo ? "the demo" : "Jira"}`}</button
      >
    </div>
  {/if}
</dialog>

<style>
  .edit {
    width: min(640px, calc(100vw - 32px));
    max-height: calc(100dvh - 32px);
    overflow: auto;
    box-sizing: border-box;
    padding: 20px;
    border: 1px solid var(--border);
    border-radius: 12px;
    background: var(--surface);
    color: var(--ink);
  }
  .edit::backdrop {
    background: rgb(8 12 10 / 55%);
  }
  .edit p {
    margin: 0 0 10px;
  }
  .confirm-actions {
    display: flex;
    justify-content: flex-end;
    gap: 10px;
    margin-top: 6px;
  }
  .confirm-actions .btn {
    min-height: 44px;
  }
  .field {
    display: grid;
    gap: 6px;
    margin-bottom: 14px;
    font-size: 14px;
    font-weight: 600;
  }
  .field select,
  .field textarea {
    font: inherit;
    font-weight: 400;
    font-size: 15px;
    color: var(--ink);
    background: var(--surface);
    border: 1px solid var(--border-strong);
    border-radius: 8px;
    padding: 8px 10px;
    min-height: 44px;
    box-sizing: border-box;
    width: 100%;
  }
  .field textarea {
    resize: vertical;
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 14px;
    line-height: 1.45;
  }
  .hint {
    font-weight: 400;
    font-size: 13px;
    color: var(--text-2);
  }
  .lost {
    margin: -6px 0 14px;
  }
  .warning {
    color: var(--danger);
  }
  .edit h2 {
    margin: 0 0 12px;
    font-family: var(--font-display);
    font-size: 19px;
  }
  .edit p {
    font-size: 15px;
    line-height: 1.45;
  }
</style>
