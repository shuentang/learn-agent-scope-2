# Start Credential Binding

> Open a session and return the URL the operator must approve.

Returns immediately; the client polls for the outcome, and each poll
is what advances the session.



## OpenAPI

````yaml /en/versions/2.0.9/deploy/openapi.json post /channels/bindings
openapi: 3.1.0
info:
  title: AgentScope
  version: 2.0.9
servers: []
security: []
paths:
  /channels/bindings:
    post:
      tags:
        - channels
      summary: Start Credential Binding
      description: |-
        Open a session and return the URL the operator must approve.

        Returns immediately; the client polls for the outcome, and each poll
        is what advances the session.
      operationId: start_credential_binding_channels_bindings_post
      parameters:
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
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/StartCredentialBindingRequest'
      responses:
        '200':
          description: Successful Response
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/BindingView'
        '422':
          description: Validation Error
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/HTTPValidationError'
components:
  schemas:
    StartCredentialBindingRequest:
      properties:
        channel_type:
          type: string
          title: Channel Type
          description: Channel type id, e.g. 'feishu'.
      type: object
      required:
        - channel_type
      title: StartCredentialBindingRequest
      description: Request body for opening a credential-binding session.
    BindingView:
      properties:
        binding_id:
          type: string
          title: Binding Id
        state:
          $ref: '#/components/schemas/BindingState'
        verification_url:
          type: string
          title: Verification Url
          default: ''
        error:
          type: string
          title: Error
          default: ''
        retry_after_secs:
          type: integer
          title: Retry After Secs
          default: 5
      type: object
      required:
        - binding_id
        - state
      title: BindingView
      description: What a client is allowed to see while a session is open.
    HTTPValidationError:
      properties:
        detail:
          items:
            $ref: '#/components/schemas/ValidationError'
          type: array
          title: Detail
      type: object
      title: HTTPValidationError
    BindingState:
      type: string
      enum:
        - pending
        - authorized
        - failed
        - cancelled
      title: BindingState
      description: Where a binding session is in its lifecycle.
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

