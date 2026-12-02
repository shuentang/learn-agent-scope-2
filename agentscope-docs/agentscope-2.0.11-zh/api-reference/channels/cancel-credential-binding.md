# Cancel Credential Binding

> Abandon the session, from whichever replica takes this call.



## OpenAPI

````yaml /en/versions/2.0.9/deploy/openapi.json post /channels/bindings/{binding_id}/cancel
openapi: 3.1.0
info:
  title: AgentScope
  version: 2.0.9
servers: []
security: []
paths:
  /channels/bindings/{binding_id}/cancel:
    post:
      tags:
        - channels
      summary: Cancel Credential Binding
      description: Abandon the session, from whichever replica takes this call.
      operationId: cancel_credential_binding_channels_bindings__binding_id__cancel_post
      parameters:
        - name: binding_id
          in: path
          required: true
          schema:
            type: string
            title: Binding Id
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
                $ref: '#/components/schemas/ChannelActionResponse'
        '422':
          description: Validation Error
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/HTTPValidationError'
components:
  schemas:
    ChannelActionResponse:
      properties:
        status:
          type: string
          title: Status
          description: New lifecycle status, e.g. 'enabled'.
      type: object
      required:
        - status
      title: ChannelActionResponse
      description: Result of an enable/disable action.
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

