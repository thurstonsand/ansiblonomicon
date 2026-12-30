# Eight Sleep

Register the hosted app as `eight-sleep` before the first deploy. Each user links their own account in Executor’s Accounts tab. [Eight Sleep](https://public-api.8slp.net/connectors) limits hosted sign-in to supported clients. OAuth discovery alone does not confirm that Eight Sleep accepts Executor’s callback. Revoke access in [Connected apps](https://auth-api.8slp.net/v1/ui/connections).

The app requests sleep, device and control permissions. Only the six documented reads skip approval. Use Browser approval on connections that can control the Pod or change alarms. Automatic approval accepts changes on your behalf.
