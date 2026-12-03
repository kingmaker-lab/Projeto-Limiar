CLASS zcl_hermes_rules DEFINITION PUBLIC FINAL CREATE PUBLIC.
  PUBLIC SECTION.
    CLASS-METHODS validate
      IMPORTING iv_kind TYPE string
                iv_gross TYPE i
                iv_discount TYPE i
                iv_declared_net TYPE i
      RETURNING VALUE(rv_code) TYPE string.
ENDCLASS.

CLASS zcl_hermes_rules IMPLEMENTATION.
  METHOD validate.
    DATA lv_net TYPE i.
    IF iv_kind <> 'NFE' AND iv_kind <> 'CTE'.
      rv_code = 'UNKNOWN_KIND'.
    ELSEIF iv_gross <= 0 OR iv_discount < 0 OR iv_discount > iv_gross.
      rv_code = 'INVALID_AMOUNTS'.
    ELSE.
      lv_net = iv_gross - iv_discount.
      IF lv_net = iv_declared_net.
        rv_code = 'OK'.
      ELSE.
        rv_code = 'NET_MISMATCH'.
      ENDIF.
    ENDIF.
  ENDMETHOD.
ENDCLASS.
