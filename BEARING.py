import numpy as np 

class Bearing:
    def __init__(self, number_of_fasteners, t, width, height, e_1, e_2, f_x, f_z, sigma_max):
        self.n_f = number_of_fasteners
        self.w = width
        self.h = height 
        self.e_1 = e_1
        self.e_2 = e_2
        self.f_x = f_x
        self.f_z = f_z 

        #max allowable stress for the material of the fastener
        self.sigma_max = sigma_max
        
        #t_2
        self.t = t 

    def calculate_area(self):
        diameters = []
        for i in range(1, self.n_f + 1):
            while True:
                try:
                    d = float(input(f"Diameter for fastener {i} of {self.n_f}: "))
                except ValueError:
                    print("Please enter a number, using '.' for decimals.")
                    continue
                if d <=0:
                    print("Diameter must be bigger than zero.")
                    continue
                diameters.append(d)
                break

        self.fastener_diameters = np.array(diameters)
        self.area = (self.fastener_diameters ** 2) * (np.pi/4)
        return self.area, self.fastener_diameters

    def position_matrix(self):  
        if self.n_f % 2 == 0:
            self.pos_matrix = np.zeros((3, self.n_f))
            for f in range(self.n_f):
                self.pos_matrix[0, f] = ((-1)**f) * ((self.w-2*self.e_2)/2)
                self.pos_matrix[1, f] = 0
                if f < 2: 
                    self.pos_matrix[2, f] = ((self.h)/2 - self.e_1)
                elif 2 <= f < 4: 
                    self.pos_matrix[2, f] = -((self.h)/2 - self.e_1)
                else:
                    d_z = (self.h - 2 * self.e_1)/((self.n_f-2)/2)
                    max_diameter = np.max(self.fastener_diameters)
                    if d_z <= max_diameter or :
                         raise ValueError(f"The fastener spacing is not enough.")
                    else: 
                        self.pos_matrix[2, f] = ((self.h)/2 - self.e_1) - int(f/2 - 1) * d_z
                        
        else:
            return ValueError
        
        return self.pos_matrix

    #print(position_matrix(4, 10, 10, 0.1, 0.1))

    # solving 4.5 using the position matrix
    def determine_cg(self):
        x_row = self.pos_matrix[0, :]
        z_row = self.pos_matrix[2, :]
        x_cg = (np.dot(x_row, self.area))/(np.sum(self.area))
        z_cg = (np.dot(z_row, self.area))/(np.sum(self.area))
        y_cg = 0 
        self.cg_pos = np.array([x_cg, y_cg, z_cg])
        return self.cg_pos


    #solving 4.6 (calculating the forces that need to be resisted by the fasteners)
    def calculate_forces(self):
        f_cg = np.sqrt((self.f_x**2) + (self.f_z**2))
        f_inplane_x = self.f_x/self.n_f
        f_inplane_z = self.f_z/self.n_f
        
        moment_y = self.cg_pos[0] * self.f_z - self.f_x * self.cg_pos[2]
        moment = np.array([0, moment_y, 0])

        #determine the position vectors wrt the cg position
        r_matrix = self.pos_matrix - self.cg_pos[:, np.newaxis]

        #determine the cross-product of M and r, this gives us a force in xz plane
        m_cross_r = np.cross(moment, r_matrix, axis = 0) #3xn

        #then calculate the area moment of inertia
        moment_of_inertia = np.sum((r_matrix ** 2) * self.area)

        f_inplane_my = (m_cross_r * self.area)/moment_of_inertia

        #based on the applied Fx and Fz determine a matrix to include f_inplanex and f_inplanez    
        force_x_z = np.zeros_like(r_matrix)
        force_x_z[0, :] = f_inplane_x
        force_x_z[2, :] = f_inplane_z
        
        total_forces = f_inplane_my + force_x_z

        self.final_forces = np.zeros(self.n_f)
        for i in range(self.n_f):
            self.final_forces[i] = np.sqrt(total_forces[0][i]**2 + total_forces[1][i]**2 + total_forces[2][i]**2)
        
        return self.final_forces, f_cg, f_inplane_x, f_inplane_z, f_inplane_my

    def calculate_bearing_stress(self):
        P = self.final_forces
        D = self.fastener_diameters
        self.bearing_stress = P/(D*self.t)
        margin = self.bearing_stress - self.sigma_max
        for el in range(len(margin)):
            if margin[el] < 0:
                self.fastener_diameters[el]  

    def iterate(self):
