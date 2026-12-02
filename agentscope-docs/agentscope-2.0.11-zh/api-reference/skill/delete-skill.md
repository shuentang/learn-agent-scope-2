# Delete Skill

> Remove a skill from the user's library.

Workspaces that already hold this skill keep their copy — the files
were extracted into the workspace, and this record was only where
they came from.



## OpenAPI

````yaml /en/versions/2.0.6/deploy/openapi.json delete /skill/{skill_id}
openapi: 3.1.0
info:
  title: AgentScope
  version: 2.0.6
servers: []
security: []
paths:
  /skill/{skill_id}:
    delete:
      tags:
        - skill
      summary: Delete Skill
      description: |-
        Remove a skill from the user's library.

        Workspaces that already hold this skill keep their copy — the files
        were extracted into the workspace, and this record was only where
        they came from.
      operationId: delete_skill_skill__skill_id__delete
      parameters:
        - name: skill_id
          in: path
          required: true
          schema:
            type: string
            title: Skill Id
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

