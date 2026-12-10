CLASS zcl_hermes_rules DEFINITION PUBLIC FINAL CREATE PUBLIC.
  PUBLIC SECTION.
    CLASS-METHODS validate_decimal
      IMPORTING iv_kind TYPE string
                iv_gross_units TYPE i
                iv_discount_units TYPE i
                iv_declared_cents TYPE i
      RETURNING VALUE(rv_code) TYPE string.
    CLASS-METHODS reconcile_decimal
      IMPORTING iv_gross_units TYPE i
                iv_discount_units TYPE i
      RETURNING VALUE(rv_cents) TYPE i.
    CLASS-METHODS validate
      IMPORTING iv_kind TYPE string
                iv_gross TYPE i
                iv_discount TYPE i
                iv_declared_net TYPE i
      RETURNING VALUE(rv_code) TYPE string.
ENDCLASS.

CLASS zcl_hermes_rules IMPLEMENTATION.
  METHOD validate_decimal.
    IF iv_kind <> 'NFE' AND iv_kind <> 'CTE'.
      rv_code = 'UNKNOWN_KIND'.
    ELSEIF iv_gross_units <= 0 OR iv_discount_units < 0 OR iv_discount_units > iv_gross_units.
      rv_code = 'INVALID_AMOUNTS'.
    ELSEIF reconcile_decimal( iv_gross_units = iv_gross_units
                              iv_discount_units = iv_discount_units ) <> iv_declared_cents.
      rv_code = 'NET_MISMATCH'.
    ELSE.
      rv_code = 'OK'.
    ENDIF.
  ENDMETHOD.

  METHOD reconcile_decimal.
    " Inputs are signed ten-thousandths, each bounded to +/- 1000000000.
    DATA lv_net TYPE i.
    DATA lv_magnitude TYPE i.
    lv_net = iv_gross_units - iv_discount_units.
    lv_magnitude = abs( lv_net ).
    " Round the net once to cents. Exact halves go away from zero.
    rv_cents = lv_magnitude DIV 100.
    IF lv_magnitude MOD 100 >= 50.
      rv_cents = rv_cents + 1.
    ENDIF.
    IF lv_net < 0 AND rv_cents <> 0.
      rv_cents = 0 - rv_cents.
    ENDIF.
  ENDMETHOD.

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
