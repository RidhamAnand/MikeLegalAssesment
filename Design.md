1. Concurrency: how did you prevent negative credits?

Before accessing credit information I place a lock on the relevant tenant record using select … for update. Each of the five requests accesses the most up-to-date information. Both the credit reduction and job creation are part of a single transaction – therefore only one request will successfully process (and reduce) 1 credit and the remaining four will receive a 402 response. A check constraint is used to provide further protection.


2. Idempotency race: what if two identical keys arrive together?

Again both requests relate to the same tenant. One acquires the lock, sets up a job and reduces a credit (committing changes) before the second acquires the lock. It then identifies and returns that job (with a 200 response) without recharging. Where the request data is different, 409 is returned. As mentioned above, a unique constraint on both tenant and idempotency key avoids duplicate requests.


3. Crash recovery: what if the worker crashes while a job is processing?

As mentioned my code does not address this situation, the job continues to process and the credit is reduced. However, in practice I would use Kafka to pass jobs to workers. A transactional outbox would ensure that a job’s message is not lost and workers would not commit their processing offset until they had stored the job’s final status. Should a worker fail during processing, the job will be resent for re-processing.


When a job’s lock times-out a worker may re-acquire it and re-process. A capped number of re-tries will be made and any job which repeatedly fails will be moved to a dead letter topic. It will then be labelled as failed and refunded. As noted earlier, processing must be made idempotent to allow for the possibility of multiple message deliveries.

