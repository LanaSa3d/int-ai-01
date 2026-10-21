alter table public.audit_events
drop constraint if exists audit_events_event_type_check;

alter table public.audit_events
add constraint audit_events_event_type_check
check (event_type in ('answer', 'feedback', 'conversation_delete', 'document_delete'));
