# List Skills

> Return all skills available in the session's workspace.



## OpenAPI

````yaml /en/versions/2.0.2/deploy/openapi.json get /workspace/skill
openapi: 3.1.0
info:
  title: AgentScope
  version: 2.0.1
servers: []
security: []
paths:
  /workspace/skill:
    get:
      tags:
        - workspace
      summary: List Skills
      description: Return all skills available in the session's workspace.
      operationId: list_skills_workspace_skill_get
      parameters:
        - name: agent_id
          in: query
          required: true
          schema:
            type: string
            title: Agent Id
        - name: session_id
          in: query
          required: true
          schema:
            type: string
            title: Session Id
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
        '200':
          description: Successful Response
          content:
            application/json:
              schema:
                type: array
                items:
                  $ref: '#/components/schemas/Skill'
                title: Response List Skills Workspace Skill Get
        '422':
          description: Validation Error
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/HTTPValidationError'
components:
  schemas:
    Skill:
      properties:
        name:
          type: string
          title: Name
        description:
          type: string
          title: Description
        dir:
          type: string
          title: Dir
        markdown:
          type: string
          title: Markdown
        updated_at:
          type: number
          title: Updated At
      type: object
      required:
        - name
        - description
        - dir
        - markdown
        - updated_at
      title: Skill
      description: The agent skill class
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

