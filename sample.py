n=15
for i in range(n):
	for j in range(n):
		if(i==j or j==0 or  i+j==n-1 or j==n-1):
			print("*",end=' ')
		else:
			print(" ",end=' ')
	print()