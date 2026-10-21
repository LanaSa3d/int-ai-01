-- A transaction timestamp is shared by both messages in one exchange.
-- An identity gives every message a stable insertion order for history and context.
alter table public.messages
    add column sequence_no bigint generated always as identity;

create unique index messages_sequence_no on public.messages (sequence_no);
