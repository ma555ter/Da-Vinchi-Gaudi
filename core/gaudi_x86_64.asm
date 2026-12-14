default rel
global gaudi_step_504

struc gaudi_state64
    .z1_re:      resq 1   ; +0x00: Re(z1) [шестерня 24]
    .z1_im:      resq 1   ; +0x08: Im(z1)
    .z2_re:      resq 1   ; +0x10: Re(z2) [шестерня 21]
    .z2_im:      resq 1   ; +0x18: Im(z2)
    .p13_re:     resq 1   ; +0x20: Re(p13) [прецессия 13]
    .p13_im:     resq 1   ; +0x28: Im(p13)
    .tick_chir:  resq 1   ; +0x30: Биты [0..62] = tick, Бит 63 = chirality
    .throat_rem: resq 1   ; +0x38: Обратный счётчик горловины [168 -> 0]
endstruc

section .rodata
align 16
rotor_24:        dq 0.9659258262890683,  0.25881904510252074
rotor_21:        dq 0.9555728057861407, -0.29475517441090420
rotor_13:        dq 0.9999958601151099,  0.00287745661942849
klein_conj_mask: dq 0x0000000000000000,  0x8000000000000000
tick_mask:       dq 0x7FFFFFFFFFFFFFFF
chir_bit:        dq 0x8000000000000000

section .text

%macro CMUL_SIMD 4
    movapd   %3, %1
    unpcklpd %3, %3
    mulpd    %3, %2

    movapd   %4, %1
    unpckhpd %4, %4
    shufpd   %2, %2, 1
    mulpd    %4, %2
    shufpd   %2, %2, 1

    addsubpd %3, %4
    movapd   %1, %3
%endmacro

%macro OP_GAUDI_STEP 1
    movapd  xmm0, [%1 + gaudi_state64.z1_re]
    movapd  xmm1, [%1 + gaudi_state64.z2_re]
    movapd  xmm2, [%1 + gaudi_state64.p13_re]

    movapd  xmm3, [rotor_24]
    CMUL_SIMD xmm0, xmm3, xmm4, xmm5

    movapd  xmm3, [rotor_21]
    CMUL_SIMD xmm1, xmm3, xmm4, xmm5

    movapd  xmm3, [rotor_13]
    CMUL_SIMD xmm2, xmm3, xmm4, xmm5
    movapd  [%1 + gaudi_state64.p13_re], xmm2

    dec     qword [%1 + gaudi_state64.throat_rem]
    setz    al
    movzx   eax, al
    neg     rax

    mov     rdx, 168
    and     rdx, rax
    add     [%1 + gaudi_state64.throat_rem], rdx

    movq    xmm3, rax
    punpcklqdq xmm3, xmm3

    movapd  xmm4, xmm0
    CMUL_SIMD xmm4, xmm2, xmm5, xmm6
    xorpd   xmm4, xmm0
    andpd   xmm4, xmm3
    xorpd   xmm0, xmm4

    movapd  xmm6, [klein_conj_mask]

    movapd  xmm4, xmm1
    xorpd   xmm4, xmm6

    movapd  xmm5, xmm0
    xorpd   xmm5, xmm6

    xorpd   xmm4, xmm0
    andpd   xmm4, xmm3
    xorpd   xmm0, xmm4

    xorpd   xmm5, xmm1
    andpd   xmm5, xmm3
    xorpd   xmm1, xmm5

    movapd  [%1 + gaudi_state64.z1_re], xmm0
    movapd  [%1 + gaudi_state64.z2_re], xmm1

    mov     rcx, [%1 + gaudi_state64.tick_chir]
    mov     rdx, [chir_bit]
    and     rdx, rax
    xor     rcx, rdx

    mov     rsi, [tick_mask]
    mov     rdi, rcx
    and     rdi, rsi
    inc     rdi
    xor     edx, edx
    cmp     rdi, 504
    cmove   rdi, rdx

    not     rsi
    and     rcx, rsi
    or      rcx, rdi
    mov     [%1 + gaudi_state64.tick_chir], rcx
%endmacro

gaudi_step_504:
    test    rsi, rsi
    jz      .done
.loop:
    push    rsi
    push    rdi
    OP_GAUDI_STEP rdi
    pop     rdi
    pop     rsi
    dec     rsi
    jnz     .loop
.done:
    ret
