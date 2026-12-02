# Delete a run

> Delete one run and the conversations it opened.

Args:
    sop_run_id (`str`):
        The run to delete.
    user_id (`str`):
        Injected authenticated user id.
    service (`SOPService`):
        Injected SOP service.



## OpenAPI

````yaml /en/versions/2.0.9/deploy/openapi.json delete /sop/runs/{sop_run_id}
openapi: 3.1.0
info:
  title: AgentScope
  version: 2.0.9
servers: []
security: []
paths:
  /sop/runs/{sop_run_id}:
    delete:
      tags:
        - sop
      summary: Delete a run
      description: |-
        Delete one run and the conversations it opened.

        Args:
            sop_run_id (`str`):
                The run to delete.
            user_id (`str`):
                Injected authenticated user id.
            service (`SOPService`):
                Injected SOP service.
      operationId: delete_sop_run_sop_runs__sop_run_id__delete
      parameters:
        - name: sop_run_id
          in: path
          required: true
          schema:
            type: string
            title: Sop Run Id
        - name: x-user-id
          in: header
          required: true
          schema:
            type: string
            description: >-
              Caller's user ID. Temporary header-based identity; will be
              replaced by JWT auth.
            title: X-User-Id
          description: >-
            Caller's user ID. Temporary header-based identity; will be replaced
            by JWT auth.
      responses:
        '204':
          description: Successful Response
        '404':
          description: Not found
        '422':
          description: Validation Error
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/HTTPValidationError'
components:
  schemas:
    HTTPValidationError:
      properties:
        detail:
          items:
            $ref: '#/components/schemas/ValidationError'
          type: array
          title: Detail
      type: object
      title: HTTPValidationError
    ValidationError:
      properties:
        loc:
          items:
            anyOf:
              - type: string
              - type: integer
          type: array
          title: Location
        msg:
          type: string
          title: Message
        type:
          type: string
          title: Error Type
        input:
          title: Input
        ctx:
          type: object
          title: Context
      type: object
      required:
        - loc
        - msg
        - type
      title: ValidationError

````

