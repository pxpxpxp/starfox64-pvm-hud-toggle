.set noreorder
.text
.globl fox_single_hud
.globl fox_boss_hud
.globl fox_countdown_hud
.globl fox_vs_hud
.globl fox_input
.globl hud_visible

# Leave a harmless entry point for the unused alternate pause routine.
    jr      $ra
     nop

fox_single_hud:
    lui     $t9, %hi(single_update)
    b       draw_hud
     addiu  $t9, $t9, %lo(single_update)
fox_boss_hud:
    lui     $t9, %hi(boss_update)
    b       draw_hud
     addiu  $t9, $t9, %lo(boss_update)
fox_countdown_hud:
    lui     $t9, %hi(countdown_update)
    b       draw_hud
     addiu  $t9, $t9, %lo(countdown_update)
fox_vs_hud:
    lui     $t9, %hi(vs_update)
    addiu   $t9, $t9, %lo(vs_update)

# These routines also advance gameplay state. Suppress only the commands
# they append to the RSP display list while the gameplay HUD is hidden.
draw_hud:
    lui     $t0, %hi(hud_visible)
    lbu     $t0, %lo(hud_visible)($t0)
    bnez    $t0, draw_native
     nop
    addiu   $sp, $sp, -32
    sw      $ra, 28($sp)
    sw      $s0, 24($sp)
    sw      $s1, 20($sp)
    lui     $s0, %hi(display_cursor)
    jalr    $t9
     lw     $s1, %lo(display_cursor)($s0)
    sw      $s1, %lo(display_cursor)($s0)
    lw      $s1, 20($sp)
    lw      $s0, 24($sp)
    lw      $ra, 28($sp)
    jr      $ra
     addiu  $sp, $sp, 32
draw_native:
    jr      $t9
     nop

fox_input:
    lui     $t0, %hi(main_controller)
    lw      $t0, %lo(main_controller)($t0)
    sll     $t1, $t0, 1
    addu    $t0, $t0, $t1
    sll     $t0, $t0, 1
    lui     $t1, %hi(controller_hold)
    addu    $t1, $t1, $t0
    lhu     $t2, %lo(controller_hold)($t1)
    andi    $t3, $t2, 0x2200
    ori     $t4, $zero, 0x2200
    bne     $t3, $t4, update_native
     lui    $t4, %hi(controller_press)
    addu    $t4, $t4, $t0
    lhu     $t3, %lo(controller_press)($t4)
    andi    $t5, $t3, 0x2200
    beqz    $t5, mask_chord
     lui    $t5, %hi(hud_visible)
    lbu     $t6, %lo(hud_visible)($t5)
    xori    $t6, $t6, 1
    sb      $t6, %lo(hud_visible)($t5)

# Mask the chord for flight controls. Restore native samples for the next
# controller update, which uses the held sample for edge detection.
mask_chord:
    andi    $t5, $t2, 0xddff
    sh      $t5, %lo(controller_hold)($t1)
    andi    $t5, $t3, 0xddff
    sh      $t5, %lo(controller_press)($t4)
    addiu   $sp, $sp, -40
    sw      $ra, 36($sp)
    sw      $t1, 32($sp)
    sw      $t2, 28($sp)
    sw      $t4, 24($sp)
    jal     native_play_update
     sw     $t3, 20($sp)
    lw      $t1, 32($sp)
    lw      $t2, 28($sp)
    lw      $t4, 24($sp)
    lw      $t3, 20($sp)
    sh      $t2, %lo(controller_hold)($t1)
    sh      $t3, %lo(controller_press)($t4)
    lw      $ra, 36($sp)
    jr      $ra
     addiu  $sp, $sp, 40
update_native:
    j       native_play_update
     nop

.balign 4
hud_visible:
.word 0
