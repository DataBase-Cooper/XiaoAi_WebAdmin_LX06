"""T12 host-only business draft. Consumes B's AnnounceStub, no second TTS.
window exposes poll()/prompt_done(played, now)/cancel(now). B supplies its clock
and the completion injection. This file never connects a device or plays audio.
"""
class PromptConsumer:
    def __init__(self, window, announce, clock, owner, epoch):
        self.window, self.announce, self.clock = window, announce, clock
        self.owner, self.epoch = owner, epoch
        self.sequence = 0
        self.pending = None
        self.cancelled = False
        self.done = False

    def poll(self):
        if self.cancelled or self.done or self.pending:
            return
        final, outcome = self.window.poll()
        if not outcome.prompt:
            self.done = bool(final)
            return
        self.sequence += 1
        request = dict(task_id=f'wt1-{self.owner}-{self.epoch}',
                       command_id=f'prompt-{self.sequence}', text=outcome.prompt)
        state = self.announce.result(request)
        if state != 'queued':
            self.window.cancel(self.clock.ms)
            self.done = True
            return
        self.pending = (request, bool(outcome.prompt_pending), bool(final))
        # B drives poll(busy)/finish(status) and returns a correlated callback.
        # A must not force busy=False or drain another consumer's shared queue.

    def complete(self, status, command_id, owner, epoch):
        # TTS completion belongs to this exact request, not just this window.
        # A late first reask callback must never finish a later terminal prompt.
        if (not self.pending or (owner, epoch) != (self.owner, self.epoch) or
                command_id != self.pending[0]['command_id'] or
                status not in ('done', 'failed', 'cancelled')):
            return False
        _, reask, final = self.pending
        self.pending = None
        if self.cancelled:
            return True
        if reask:
            rc = self.window.prompt_done(status == 'done', self.clock.ms)
            self.done = status != 'done' or rc == -1
        else:
            self.done = final
        return True

    def cancel(self, owner, epoch):
        if (owner, epoch) != (self.owner, self.epoch):
            return False
        self.cancelled = True
        self.window.cancel(self.clock.ms)
        # K5 fixture requires explicit cancelled completion; no fabricated drain.
        return True
