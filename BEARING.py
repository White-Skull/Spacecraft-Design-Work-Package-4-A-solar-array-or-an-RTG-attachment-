import numpy as np
import warnings

# pitch limits as given in the reader (based on the material of the plate)
PITCH_LIMITS = {  # (min, max) in multiples of D (= diameter)
    "metal": (2.0, 3.0),
    "composite": (4.0, 5.0),
}


class Bearing:
    def __init__(
        self,
        diameters,
        t,
        width,
        height,
        e_1,
        e_2,
        f_x,
        f_z,
        sigma_br,
        material="metal",
        safety_factor=1.5,
    ):
        material = material.lower()
        if material not in PITCH_LIMITS:
            raise ValueError(f"Material must be one of {list(PITCH_LIMITS)}")
        self.material = material

        self.fastener_diameters = np.array(diameters, dtype=float)
        self.n_f = len(self.fastener_diameters)

        # Add a check for the number of fasteners. In this design we need more than the default 4 (one at each corner) & we want n_f to be even
        if self.n_f < 4 or self.n_f % 2 != 0:
            raise ValueError("Number of fasteners must be even and >= 4")

        # Define geometric parameters
        self.w, self.h, self.t = width, height, t
        self.e_1, self.e_2 = e_1, e_2

        # Define forces and stresses
        self.f_x, self.f_z = f_x, f_z
        self.sigma_plate, self.sf = sigma_br, safety_factor

        # Pass the calculation for area here
        self.area = np.pi * (self.fastener_diameters**2) / 4

    def position_matrix(self):
        """
        Positioning Logic:
        x points left, z points up. Even f -> left column (x > 0), odd f -> right column (x < 0).
        f = 0,1: top row; f = 2,3: bottom row; f >= 4: in-between rows from top to bottom.
        """

        max_diameter = np.max(self.fastener_diameters)
        min_diameter = np.min(self.fastener_diameters)

        n_rows = self.n_f // 2

        # the reader says  the edge distance, (distance between edge of the plate and nearest
        # fastener should be minimum 1.5 D2 (with D2 being the fastener diameter)). So define the necessary condition
        if np.any(self.e_2 < 1.5 * self.fastener_diameters):
            raise ValueError("e2 < 1.5*D for at least one of the fasteners")

        # now for the four corner fasteners also check the vertical edge distance:
        # labelling here was done CW starting from 1 with the Up-Left fastener
        d_corner = self.fastener_diameters[:4]
        if np.any(self.e_1 < 1.5 * d_corner):
            raise ValueError("e1 < 1.5*D, for at least one corner fastener")

        # pitches (centre to centre)
        pitch_x = self.w - 2 * self.e_2
        d_z = (self.h - 2 * self.e_1) / (n_rows - 1)

        # pitch limits
        pitch_min, pitch_max = PITCH_LIMITS[self.material]

        # note that for the following checks min diameter is used for checking for overdesign and max diameter is used to
        # check for not enough space.
        for name, pitch in (("x", pitch_x), ("z", d_z)):
            if pitch < pitch_min * max_diameter:
                raise ValueError(f"{name}-pitch < {pitch_min}*D for {self.material}")
            if pitch > pitch_max * min_diameter:
                warnings.warn(f"{name}-pitch > {pitch_max}*D: plate larger than needed. You may want to reduce size of the plate in {name}-direction")

        self.pos_matrix = np.zeros((3, self.n_f))

        for f in range(self.n_f):
            self.pos_matrix[0, f] = ((-1) ** f) * ((self.w - 2 * self.e_2) / 2)

            # y = 0 on the plate
            self.pos_matrix[1, f] = 0

            if f < 2:
                self.pos_matrix[2, f] = (self.h) / 2 - self.e_1

            elif 2 <= f < 4:
                self.pos_matrix[2, f] = -((self.h) / 2 - self.e_1)

            else:
                self.pos_matrix[2, f] = ((self.h) / 2 - self.e_1) - int(f / 2 - 1) * d_z

        return self.pos_matrix

    # solving 4.5 using the position matrix
    def determine_cg(self):
        x_row = self.pos_matrix[0, :]
        z_row = self.pos_matrix[2, :]
        x_cg = (np.dot(x_row, self.area)) / (np.sum(self.area))
        z_cg = (np.dot(z_row, self.area)) / (np.sum(self.area))
        y_cg = 0
        self.cg_pos = np.array([x_cg, y_cg, z_cg])
        return self.cg_pos

    # solving 4.6 (calculating the forces that need to be resisted by the fasteners)
    def calculate_forces(self):
        f_cg = np.sqrt((self.f_x**2) + (self.f_z**2))
        f_inplane_x = self.f_x / self.n_f
        f_inplane_z = self.f_z / self.n_f

        moment_y = self.cg_pos[0] * self.f_z - self.f_x * self.cg_pos[2]
        moment = np.array([0, moment_y, 0])

        # determine the position vectors wrt the cg position
        r_matrix = self.pos_matrix - self.cg_pos[:, np.newaxis]

        # determine the cross-product of M and r, this gives us a force in xz plane
        m_cross_r = np.cross(moment, r_matrix, axis=0)  # 3xn

        # then calculate the area moment of inertia
        J = np.sum((r_matrix**2) * self.area)

        f_inplane_my = (m_cross_r * self.area) / J

        # based on the applied Fx and Fz determine a matrix to include f_inplanex and f_inplanez
        force_x_z = np.zeros_like(r_matrix)
        force_x_z[0, :] = f_inplane_x
        force_x_z[2, :] = f_inplane_z

        total_forces = f_inplane_my + force_x_z

        self.final_forces = np.zeros(self.n_f)
        for i in range(self.n_f):
            self.final_forces[i] = np.sqrt(
                total_forces[0][i] ** 2
                + total_forces[1][i] ** 2
                + total_forces[2][i] ** 2
            )

        return self.final_forces, f_cg, f_inplane_x, f_inplane_z, f_inplane_my

    # Solving 4.7
    def calculate_bearing_stress(self):
        self.bearing_stress = self.final_forces / (self.fastener_diameters * self.t)
        # calculate the margin of safety (according to eq. 4.9 in the reader: ALLOWABLE/APPLIED - 1)
        self.ms = (self.sigma_plate) / (self.sf * self.bearing_stress) - 1
        return self.ms

    def analyse(self):
        self.area = (self.fastener_diameters**2) * (np.pi / 4)
        self.position_matrix()  # raises ValueError if fasteners overlap
        self.determine_cg()
        self.calculate_forces()
        return self.calculate_bearing_stress()

    def iterate(self, d_start=0.5e-3, delta_d=1e-4, d_limit=0.05):
        '''
        Logic of iteration:
        1. Pick a starting diameter and a step size (delta_d).
        2. Set all fasteners to a certain diameter (the team is going to proceed with this assumption to simplify things)
        3. Run analyse() to get the initial margin of safety (MS) for every fastener
        4. If the worst MS>=0 everything passes and we are done.
        5. If not, add one step to D and start again.
        '''
        n_steps = int((d_limit - d_start) / delta_d)
        for k in range(n_steps):
            D = d_start + k * delta_d
            #now every iteration all the diameters will be changing so make an array that ensures this happens 
            self.fastener_diameters = np.full(self.n_f, D)
            try: 
                #starting from very small diameters (in our iteration) can result in very big pitches which would cause the warning to hit all the time
                #to avoid this from happening catch this warning and ignore it
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    ms = self.analyse()
                #however if we ran the analysis in line 186 and an error occured immediately stop the analysis
            except ValueError as err:
                raise RuntimeError(f"Geometry is infeasible at D = {D*1e3:.2f} mm before bearing passed: {err}. "
                "Increase w/h, reduce n_f, or increase t."
            ) from err
            if ms.min() >= 0:
                #now re-run the analysis one final time with all the warnings enabled (it might be the final time and we need
                #the pitch wanrings to be sure we are not overdesigning)
                self.analyse()
                A_tot = np.sum(self.area)
                return A_tot, self.fastener_diameters
            
        #however if it didn't converge --> increase number of fasteners or thickness
        raise RuntimeError("No D below d_limit satisfies bearing; increase t or n_f")

    '''
    to use the following two methods run first the code to find min_t. Then try a value larger than this and see its margin.
    note that since the wall is much larger the edge distance is not a concern
    '''
    #now calculate the minimum thickness for the wall (sf * stress = s_allow --> stress = s_allow/sf = forces/d*t):
    def compute_min_t(self, sigma_allow_wall):
        min_thicknesses = (self.sf * self.final_forces)/(self.fastener_diameters*sigma_allow_wall)
        #the most heavily loaded fastener governs
        min_t = np.max(min_thicknesses) 
        return min_t 
    
    #additional calculations for wall thinkness to ensure the wall will not fail
    def wall_bearing_margin(self, t, sigma_allow_wall):
        #sigma_allow_wall is the allowable bearing stress for the wall based on its material
        stress = self.final_forces/(self.fastener_diameters * t)
        ms_wall = sigma_allow_wall/(self.sf * stress) - 1
        return ms_wall

#checking if the code works as it should
b = Bearing(
    diameters=[0.008] * 6, 
    t=0.0062, 
    width=0.1025, 
    height=0.072, 
    e_1=0.016, 
    e_2=0.016, 
    f_x=2295.54, 
    f_z=688.67, 
    sigma_br=145e6,
    material = "metal",
    safety_factor=1.5
)

total_area, opt_diameters = b.iterate(d_start=0.0005, delta_d=0.5e-7, d_limit=0.02)
print("\n--- Iteration Sizing ---")
print(f"Converged Fastener Diameter: {opt_diameters[0]*1000:.2f} mm")
print(f"Total Fastener Cross-Sectional Area: {total_area:.6e} m²")

margins = b.analyse()
print("--- Main Analysis ---")
print("Fastener Margins of Safety (MS):", margins)
print("Center of Gravity (CG):", b.cg_pos)
print("Final Fastener Forces (Pi):", b.final_forces)

min_thickness = b.compute_min_t(sigma_allow_wall=280e6)
wall_margins = b.wall_bearing_margin(t=0.012, sigma_allow_wall=130e6)
print("\n--- Wall Checks ---")
print(f"Minimum Required Wall Thickness: {min_thickness*1000:.3f} mm")
print("Wall Bearing Margins of Safety (for t=24mm):", wall_margins)
