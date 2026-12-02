.data
.align 3
g_limite: .space 8
.align 3
g_tasa: .space 8
.align 3
g_saludo: .space 8
.align 2
__depth: .word 0
__err_div_msg: .asciiz "[ERROR DE EJECUCION] Division entre cero"
__err_stack_msg: .asciiz "[ERROR DE EJECUCION] Desbordamiento de pila: mas de 1000 llamadas anidadas"
.align 3
dbl1: .double 0.15
str1: .asciiz "Hola, "
__noret_factorial: .asciiz "[ERROR DE EJECUCION] La funcion 'factorial' termino sin retornar un valor"
__noret_calcularImpuesto: .asciiz "[ERROR DE EJECUCION] La funcion 'calcularImpuesto' termino sin retornar un valor"
__noret_unir: .asciiz "[ERROR DE EJECUCION] La funcion 'unir' termino sin retornar un valor"
str2: .asciiz "mundo"
.align 3
dbl2: .double 0.1
str3: .asciiz "Factorial:"
__noret_main: .asciiz "[ERROR DE EJECUCION] La funcion 'main' termino sin retornar un valor"

.text
.globl main
main:
    li $t0, -8
    and $sp, $sp, $t0          # alinea la pila a 8 bytes (para los double)
    move $fp, $sp
    # limite = 5
    li $t0, 5
    la $t9, g_limite
    sw $t0, 0($t9)
    # tasa = 0.15
    la $t9, dbl1
    l.d $f0, 0($t9)
    la $t9, g_tasa
    s.d $f0, 0($t9)
    # saludo = "Hola, "
    la $t0, str1
    la $t9, g_saludo
    sw $t0, 0($t9)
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
    # func calcularImpuesto(monto):
f_calcularImpuesto:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -8
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t5 = monto * tasa
    l.d $f0, 16($fp)
    la $t9, g_tasa
    l.d $f2, 0($t9)
    mul.d $f0, $f0, $f2
    s.d $f0, -8($fp)
    # return t5
    l.d $f0, -8($fp)
    j f_calcularImpuesto_ret
    # end_func
    la $a0, __noret_calcularImpuesto
    j __error
f_calcularImpuesto_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func unir(a, b):
f_unir:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    addi $sp, $sp, -8
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # t6 = a + b
    lw $a0, 24($fp)
    lw $a1, 16($fp)
    jal __concat
    sw $v0, -8($fp)
    # return t6
    lw $v0, -8($fp)
    j f_unir_ret
    # end_func
    la $a0, __noret_unir
    j __error
f_unir_ret:
    lw $t0, __depth
    addi $t0, $t0, -1
    sw $t0, __depth
    move $sp, $fp
    lw $fp, 0($sp)
    lw $ra, 8($sp)
    addi $sp, $sp, 16
    jr $ra
    # func mostrar(texto, valor):
f_mostrar:
    addi $sp, $sp, -16
    sw $ra, 8($sp)
    sw $fp, 0($sp)
    move $fp, $sp
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # param texto
    addi $sp, $sp, -8
    lw $t0, 24($fp)
    sw $t0, 0($sp)
    # param valor
    addi $sp, $sp, -8
    lw $t0, 16($fp)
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
f_mostrar_ret:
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
    addi $sp, $sp, -176
    lw $t0, __depth
    addi $t0, $t0, 1
    sw $t0, __depth
    li $t1, 1000
    bgt $t0, $t1, __err_stack
    # limite.1 = 3
    li $t0, 3
    sw $t0, -8($fp)
    # t7 = (float) 25
    li $t0, 25
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -16($fp)
    # precio = t7
    l.d $f0, -16($fp)
    s.d $f0, -24($fp)
    # t8 = (float) limite.1
    lw $t0, -8($fp)
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -32($fp)
    # t9 = precio * t8
    l.d $f0, -24($fp)
    l.d $f2, -32($fp)
    mul.d $f0, $f0, $f2
    s.d $f0, -40($fp)
    # total = t9
    l.d $f0, -40($fp)
    s.d $f0, -48($fp)
    # param saludo
    addi $sp, $sp, -8
    la $t9, g_saludo
    lw $t0, 0($t9)
    sw $t0, 0($sp)
    # param "mundo"
    addi $sp, $sp, -8
    la $t0, str2
    sw $t0, 0($sp)
    # t10 = call unir, 2
    jal f_unir
    addi $sp, $sp, 16           # saca los argumentos
    sw $v0, -56($fp)
    # mensaje = t10
    lw $t0, -56($fp)
    sw $t0, -64($fp)
    # t11 = (float) 50
    li $t0, 50
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -72($fp)
    # t12 = total > t11
    l.d $f0, -48($fp)
    l.d $f2, -72($fp)
    c.lt.d $f2, $f0
    li $t0, 1
    bc1t __fcmp1
    li $t0, 0
__fcmp1:
    sw $t0, -80($fp)
    # if_false t12 goto L2
    lw $t0, -80($fp)
    beq $t0, $zero, L2
    # t13 = total * 0.1
    l.d $f0, -48($fp)
    la $t9, dbl2
    l.d $f2, 0($t9)
    mul.d $f0, $f0, $f2
    s.d $f0, -88($fp)
    # descuento = t13
    l.d $f0, -88($fp)
    s.d $f0, -96($fp)
    # t14 = total - descuento
    l.d $f0, -48($fp)
    l.d $f2, -96($fp)
    sub.d $f0, $f0, $f2
    s.d $f0, -104($fp)
    # total = t14
    l.d $f0, -104($fp)
    s.d $f0, -48($fp)
    # L2:
L2:
    # i = 0
    li $t0, 0
    sw $t0, -112($fp)
    # L3:
L3:
    # t15 = i < limite.1
    lw $t0, -112($fp)
    lw $t1, -8($fp)
    slt $t0, $t0, $t1
    sw $t0, -120($fp)
    # if_false t15 goto L4
    lw $t0, -120($fp)
    beq $t0, $zero, L4
    # limite.2 = i
    lw $t0, -112($fp)
    sw $t0, -128($fp)
    # t16 = (float) limite.2
    lw $t0, -128($fp)
    mtc1 $t0, $f0
    cvt.d.w $f0, $f0
    s.d $f0, -136($fp)
    # t17 = total + t16
    l.d $f0, -48($fp)
    l.d $f2, -136($fp)
    add.d $f0, $f0, $f2
    s.d $f0, -144($fp)
    # total = t17
    l.d $f0, -144($fp)
    s.d $f0, -48($fp)
    # t18 = i + 1
    lw $t0, -112($fp)
    li $t1, 1
    add $t0, $t0, $t1
    sw $t0, -152($fp)
    # i = t18
    lw $t0, -152($fp)
    sw $t0, -112($fp)
    # goto L3
    j L3
    # L4:
L4:
    # param total
    addi $sp, $sp, -8
    l.d $f0, -48($fp)
    s.d $f0, 0($sp)
    # t19 = call calcularImpuesto, 1
    jal f_calcularImpuesto
    addi $sp, $sp, 8           # saca los argumentos
    s.d $f0, -160($fp)
    # t20 = total + t19
    l.d $f0, -48($fp)
    l.d $f2, -160($fp)
    add.d $f0, $f0, $f2
    s.d $f0, -168($fp)
    # total = t20
    l.d $f0, -168($fp)
    s.d $f0, -48($fp)
    # param mensaje
    addi $sp, $sp, -8
    lw $t0, -64($fp)
    sw $t0, 0($sp)
    # param total
    addi $sp, $sp, -8
    l.d $f0, -48($fp)
    s.d $f0, 0($sp)
    # call imprimir, 2
    lw $a0, 8($sp)
    li $v0, 4                  # print_string
    syscall
    li $a0, 32
    li $v0, 11                 # espacio
    syscall
    l.d $f12, 0($sp)
    li $v0, 3                  # print_double
    syscall
    li $a0, 10
    li $v0, 11                 # salto de linea
    syscall
    addi $sp, $sp, 16           # saca los argumentos
    # param limite.1
    addi $sp, $sp, -8
    lw $t0, -8($fp)
    sw $t0, 0($sp)
    # t21 = call factorial, 1
    jal f_factorial
    addi $sp, $sp, 8           # saca los argumentos
    sw $v0, -176($fp)
    # param "Factorial:"
    addi $sp, $sp, -8
    la $t0, str3
    sw $t0, 0($sp)
    # param t21
    addi $sp, $sp, -8
    lw $t0, -176($fp)
    sw $t0, 0($sp)
    # call mostrar, 2
    jal f_mostrar
    addi $sp, $sp, 16           # saca los argumentos
    # return 0
    li $v0, 0
    j f_main_ret
    # end_func
    la $a0, __noret_main
    j __error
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
