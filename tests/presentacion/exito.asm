.data
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
__noret_factorial: .asciiz "[ERROR DE EJECUCION] La funcion 'factorial' termino sin retornar un valor"
__noret_esPar: .asciiz "[ERROR DE EJECUCION] La funcion 'esPar' termino sin retornar un valor"
str1: .asciiz "Factorial de 5:"
str2: .asciiz "Cuenta regresiva:"
str3: .asciiz "Suma de pares hasta 10:"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)
    move $fp, $sp
    # call main, 0
    jal f_main
    # halt
    li $v0, 10
    syscall
    # func factorial(n):
f_factorial:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -32
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t1 = n <= 1
    lw $t0, 16($fp)
    li $t1, 1
    sle $t0, $t0, $t1
    sw $t0, -8($fp)
    # if_false t1 goto L1
    lw $t0, -8($fp)
    beq $t0, $zero, L1
    # return 1
    li $v0, 1
    j f_factorial_ret
    # L1:
L1:
    # t2 = n - 1
    lw $t0, 16($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -16($fp)
    # param t2
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # t3 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -24($fp)
    # t4 = n * t3
    lw $t0, 16($fp)
    lw $t1, -24($fp)
    mul $t0, $t0, $t1
    sw $t0, -32($fp)
    # return t4
    lw $v0, -32($fp)
    j f_factorial_ret
    # end_func
    la $a0, __noret_factorial
    j __error
f_factorial_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func esPar(n):
f_esPar:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -32
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t5 = n / 2
    lw $t0, 16($fp)
    li $t1, 2
    beq $t1, $zero, __err_div
    div $t0, $t1
    mflo $t0
    sw $t0, -8($fp)
    # t6 = t5 * 2
    lw $t0, -8($fp)
    li $t1, 2
    mul $t0, $t0, $t1
    sw $t0, -16($fp)
    # t7 = n - t6
    lw $t0, 16($fp)
    lw $t1, -16($fp)
    sub $t0, $t0, $t1
    sw $t0, -24($fp)
    # t8 = t7 == 0
    lw $t0, -24($fp)
    li $t1, 0
    seq $t0, $t0, $t1
    sw $t0, -32($fp)
    # if_false t8 goto L3
    lw $t0, -32($fp)
    beq $t0, $zero, L3
    # return 1
    li $v0, 1
    j f_esPar_ret
    # goto L2
    j L2
    # L3:
L3:
    # return 0
    li $v0, 0
    j f_esPar_ret
    # L2:
L2:
    # end_func
    la $a0, __noret_esPar
    j __error
f_esPar_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func main():
f_main:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -80
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # param 5
    addi $sp, $sp, -8
    li $t0, 5
    sw $t0, 0($sp)
    # t9 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -8($fp)
    # param "Factorial de 5:"
    addi $sp, $sp, -8
    la $t0, str1
    sw $t0, 0($sp)
    # param t9
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
    lw $a0, 8($sp)
    li $v0, 4                  # print_string
    syscall
    li $a0, 32
    li $v0, 11                 # espacio
    syscall
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 16           # saca los argumentos
    # contador = 3
    li $t0, 3
    sw $t0, -16($fp)
    # L4:
L4:
    # t10 = contador > 0
    lw $t0, -16($fp)
    li $t1, 0
    sgt $t0, $t0, $t1
    sw $t0, -24($fp)
    # if_false t10 goto L5
    lw $t0, -24($fp)
    beq $t0, $zero, L5
    # param "Cuenta regresiva:"
    addi $sp, $sp, -8
    la $t0, str2
    sw $t0, 0($sp)
    # param contador
    addi $sp, $sp, -8
    lw $t0, -16($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
    lw $a0, 8($sp)
    li $v0, 4                  # print_string
    syscall
    li $a0, 32
    li $v0, 11                 # espacio
    syscall
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 16           # saca los argumentos
    # t11 = contador - 1
    lw $t0, -16($fp)
    li $t1, 1
    sub $t0, $t0, $t1
    sw $t0, -32($fp)
    # contador = t11
    lw $t0, -32($fp)
    sw $t0, -16($fp)
    # goto L4
    j L4
    # L5:
L5:
    # suma = 0
    li $t0, 0
    sw $t0, -40($fp)
    # i = 1
    li $t0, 1
    sw $t0, -48($fp)
    # L6:
L6:
    # t12 = i <= 10
    lw $t0, -48($fp)
    li $t1, 10
    sle $t0, $t0, $t1
    sw $t0, -56($fp)
    # if_false t12 goto L7
    lw $t0, -56($fp)
    beq $t0, $zero, L7
    # param i
    addi $sp, $sp, -8
    lw $t0, -48($fp)
    sw $t0, 0($sp)
    # t13 = call esPar, 1
    jal f_esPar
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -64($fp)
    # if_false t13 goto L8
    lw $t0, -64($fp)
    beq $t0, $zero, L8
    # t14 = suma + i
    lw $t0, -40($fp)
    lw $t1, -48($fp)
    add $t0, $t0, $t1
    sw $t0, -72($fp)
    # suma = t14
    lw $t0, -72($fp)
    sw $t0, -40($fp)
    # L8:
L8:
    # t15 = i + 1
    lw $t0, -48($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -80($fp)
    # i = t15
    lw $t0, -80($fp)
    sw $t0, -48($fp)
    # goto L6
    j L6
    # L7:
L7:
    # param "Suma de pares hasta 10:"
    addi $sp, $sp, -8
    la $t0, str3
    sw $t0, 0($sp)
    # param suma
    addi $sp, $sp, -8
    lw $t0, -40($fp)
    sw $t0, 0($sp)
    # call imprimir, 2
    lw $a0, 8($sp)
    li $v0, 4                  # print_string
    syscall
    li $a0, 32
    li $v0, 11                 # espacio
    syscall
    lw $a0, 0($sp)
    li $v0, 1                  # print_int
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 16           # saca los argumentos
    # end_func
f_main_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra

# ======================= RUNTIME =======================
# __concat: $a0 = s1, $a1 = s2  ->  $v0 = nueva cadena s1 + s2 (memoria con sbrk)
__concat:
    move $t4, $a0
    move $t5, $a1
    li $t6, 0
    move $t0, $t4
__cc_len1:
    lb $t1, 0($t0)
    beqz $t1, __cc_len2s
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len1
__cc_len2s:
    move $t0, $t5
__cc_len2:
    lb $t1, 0($t0)
    beqz $t1, __cc_alloc
    addi $t6, $t6, 1
    addi $t0, $t0, 1
    j __cc_len2
__cc_alloc:
    addi $a0, $t6, 1
    li $v0, 9
    syscall
    move $t7, $v0
    move $t0, $v0
__cc_cp1:
    lb $t1, 0($t4)
    beqz $t1, __cc_cp2
    sb $t1, 0($t0)
    addi $t0, $t0, 1
    addi $t4, $t4, 1
    j __cc_cp1
__cc_cp2:
    lb $t1, 0($t5)
    sb $t1, 0($t0)
    beqz $t1, __cc_done
    addi $t0, $t0, 1
    addi $t5, $t5, 1
    j __cc_cp2
__cc_done:
    move $v0, $t7
    jr $ra

# __strequal: $a0, $a1  ->  $v0 = 1 si son iguales, 0 si no
__strequal:
    lb $t0, 0($a0)
    lb $t1, 0($a1)
    bne $t0, $t1, __se_no
    beqz $t0, __se_yes
    addi $a0, $a0, 1
    addi $a1, $a1, 1
    j __strequal
__se_yes:
    li $v0, 1
    jr $ra
__se_no:
    li $v0, 0
    jr $ra

# Errores de ejecución: imprimen el mensaje y terminan el programa.
__err_div:
    la $a0, __err_div_msg
    j __error
__err_stack:
    la $a0, __err_stack_msg
    j __error
__error:
    li $v0, 4
    syscall
    li $a0, 10
    li $v0, 11
    syscall
    li $v0, 10
    syscall
